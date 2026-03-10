import base64
import time
import requests
from langgraph.runtime import Runtime
from langgraph.types import Command
from ai.agents.base_agent import BaseContext
from ai.agents.paper_translate_agent.const import ARCHIVE_MARKDOWN_ZIP_FORMAT, URL_EXPIRE_SEC, COS_STORAGE_HELPER_TYPE, \
    DB_STORAGE_HELPER_TYPE, LOCAL_STORAGE_HELPER_TYPE, PDF_CONVERTER_TYPE, POLLING_QUERY_INTERVAL_SEC
from ai.agents.paper_translate_agent.states.paper_translate_state import PaperTranslateOverallState
from utils.cos_storage.base_cos_storage_helper import CosStorageType
from utils.cos_storage.cos_storage_helper_provider import CosStorageHelperProvider
from utils.db_storage.db_storage_helper_provider import DbStorageHelperProvider
from utils.local_storage.base_local_storage_helper import LocalStorageType
from utils.local_storage.local_storage_helper_provider import LocalStorageHelperProvider
from utils.misc.const import HTTP_METHOD_GET
from utils.misc.exceptions import CloudServiceFailed
from utils.misc.msic import get_uuid
from utils.pdf_converter.base_pdf_converter import PDFConvertStatus
from utils.pdf_converter.pdf_converter_provider import PdfConverterProvider


def bytes_to_base64(pdf_bytes: bytes) -> str:
    """
    将PDF文件转换为base64编码

    Args:
        pdf_path: PDF文件的路径

    Returns:
        str: base64编码的字符串
    """

    base64_encoded = base64.b64encode(pdf_bytes)
    return base64_encoded.decode('utf-8')


def download_zip(url: str, save_path: str):
    """
    从URL下载ZIP文件并保存到指定路径

    Args:
        url: ZIP文件的URL
        save_path: 保存ZIP文件的路径
    """
    response = requests.get(url)
    response.raise_for_status()  # 检查请求是否成功

    with open(save_path, 'wb') as file:
        file.write(response.content)


def pdf2markdown(state: PaperTranslateOverallState, runtime: Runtime[BaseContext]) -> Command:
    """
    PDF转Markdown节点，将PDF文件转换为Markdown格式

    Args:
        state: 论文翻译状态

    Returns:
        Command: 更新状态的命令
    """

    # 获取输入参数
    user_id = runtime.context.user_id
    ai_name = runtime.context.ai_name
    request_id = runtime.context.request_id
    pdf_cos_id = state.get("pdf_cos_id")
    if not pdf_cos_id:
        raise ValueError("pdf_cos_id is required")

    cos_helper = CosStorageHelperProvider.get_helper(COS_STORAGE_HELPER_TYPE)
    db_helper = DbStorageHelperProvider.get_helper(DB_STORAGE_HELPER_TYPE)
    local_helper = LocalStorageHelperProvider.get_helper(LOCAL_STORAGE_HELPER_TYPE)

    # 执行PDF到Markdown的转换
    converter = PdfConverterProvider.get_converter(PDF_CONVERTER_TYPE)

    # 生成pdf的presigned url
    db_file = db_helper.get_file_by_id(pdf_cos_id)
    if not db_file:
        raise FileNotFoundError(f"COS 中未找到文件: id={pdf_cos_id}")
    if db_file.user_id != user_id:
        raise PermissionError(f"用户{user_id} 在COS中没有文件: id={pdf_cos_id}")
    if db_file.is_public != 0:
        raise PermissionError(f"文件{pdf_cos_id}的输入需要来自于 COS Private")
    pdf_presigned_url = cos_helper.get_presigned_url(
        CosStorageType.PRIVATE, user_id, ai_name, db_file.file_path, URL_EXPIRE_SEC, HTTP_METHOD_GET,
    )

    # 启动文档解析任务
    taskid = converter.start_task(data_url=pdf_presigned_url)

    # 获取任务结果
    while True:
        result = converter.get_task_result(taskid)
        if result.status == PDFConvertStatus.SUCCESS:
            break
        elif result.status == PDFConvertStatus.FAILED:
            raise CloudServiceFailed(f"taskid={taskid} 文档解析任务失败")
        else:
            time.sleep(POLLING_QUERY_INTERVAL_SEC)

    # 下载ZIP文件, 并上传到COS
    zip_url = result.url
    zip_filename = f"{get_uuid()}.tmp"
    zip_local_path = local_helper.get_local_path(LocalStorageType.TMP, zip_filename)

    download_zip(zip_url, zip_local_path)

    cos_filename = ARCHIVE_MARKDOWN_ZIP_FORMAT.format(request_id=request_id)
    cos_helper.store(CosStorageType.ARCHIVE, user_id, ai_name, cos_filename, data_local_path=zip_local_path)
    db_helper.create_archive(
        user_id, ai_name, request_id, cos_filename, cos_filename,
    )

    # 删除临时文件
    local_helper.delete(LocalStorageType.TMP, zip_filename)

    return Command(
        update={
            "task_id": taskid,
        }
    )
