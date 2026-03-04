import base64
import time
import requests
from pathlib import Path

from langgraph.runtime import Runtime
from langgraph.types import Command

from ai.agents.base_agent import BaseContext
from ai.agents.paper_translate_agent.const import ARCHIVE_MARKDOWN_ZIP_FORMAT, URL_EXPIRE_SEC
from ai.agents.paper_translate_agent.states.paper_translate_state import PaperTranslateOverallState
from utils.const import HTTP_METHOD_GET
from utils.helpers.cos_storage_helper import CosStorageHelper, TencentCloudRegion, CosStorageType
from utils.helpers.db_storage_helper import DBStorageHelper
from utils.helpers.local_storage_helper import LocalStorageHelper
from utils.utils import settings, get_uuid, safe_remove_local
from tencentcloud.common import credential
from tencentcloud.common.exception.tencent_cloud_sdk_exception import TencentCloudSDKException
from tencentcloud.lkeap.v20240522 import models
from tencentcloud.lkeap.v20240522.lkeap_client import LkeapClient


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
    cos_helper = CosStorageHelper(TencentCloudRegion.AP_BEIJING)
    db_helper = DBStorageHelper()
    local_helper = LocalStorageHelper()

    local_helper.log(request_id, "pdf2markdown start.")

    # 执行PDF到Markdown的转换
    try:
        secret_id = settings.tencent_cloud.secret_id
        secret_key = settings.tencent_cloud.secret_key
        tmp_root = settings.tmp_root

        # 初始化客户端
        cred = credential.Credential(secret_id, secret_key)
        client = LkeapClient(cred, "ap-guangzhou")

        # 生成pdf的presigned url
        db_file = db_helper.get_file_by_id(pdf_cos_id)
        if not db_file:
            raise FileNotFoundError(f"COS 中未找到文件: id={pdf_cos_id}")
        if db_file.user_id != user_id:
            raise PermissionError(f"用户{user_id} 在COS中没有文件: id={pdf_cos_id}")
        if db_file.is_public != 0:
            raise PermissionError(f"文件{pdf_cos_id}的输入需要来自于 COS Private")
        pdf_presigned_url = cos_helper.get_presigned_url(
            CosStorageType.PRIVATE, user_id, ai_name, db_file.file_path, HTTP_METHOD_GET, URL_EXPIRE_SEC
        )

        # 创建文档重建任务
        req1 = models.CreateReconstructDocumentFlowRequest()
        req1.FileType = "PDF"
        req1.FileUrl = pdf_presigned_url
        resp1 = client.CreateReconstructDocumentFlow(req1)
        local_helper.log(request_id, f"CreateReconstructDocumentFlow resp: {resp1}")

        # 获取任务结果
        resp2 = None
        end_status = ("Success", "Failed")
        while resp2 is None or resp2.Status not in end_status:
            req2 = models.GetReconstructDocumentResultRequest()
            req2.TaskId = resp1.TaskId
            resp2 = client.GetReconstructDocumentResult(req2)
            local_helper.log(request_id, f"GetReconstructDocumentResult resp: {resp2}")

            if resp2 is not None and resp2.Status in end_status:
                break
            else:
                time.sleep(5)

        # 检查转换是否成功
        if resp2.Status != "Success":
            raise RuntimeError(f"taskid={resp1.TaskId} 获取文档恢复结果失败: {resp2}")

        # 下载ZIP文件, 并上传到COS
        zip_url = resp2.DocumentRecognizeResultUrl
        zip_filename = f"{get_uuid()}.tmp"
        zip_local_path = Path(tmp_root) / zip_filename

        download_zip(zip_url, str(zip_local_path))
        local_helper.log(request_id, "zip download to tmp_dir success.")

        with open(zip_local_path, 'rb') as zip_file:
            zip_data = zip_file.read()
        cos_filename = ARCHIVE_MARKDOWN_ZIP_FORMAT.format(request_id=request_id)
        cos_helper.store(CosStorageType.ARCHIVE, user_id, ai_name, cos_filename, data=zip_data)
        local_helper.log(request_id, f"zip file {cos_filename} upload to cos success.")
        db_helper.create_archive(
            user_id, ai_name, request_id, cos_filename, cos_filename,
        )
        local_helper.log(request_id, f"create archive {cos_filename} success in db.")

        # 删除临时目录
        safe_remove_local(tmp_root, str(zip_local_path))
        local_helper.log(request_id, "zip_file and pdf removal success.")

    except TencentCloudSDKException as err:
        local_helper.log(request_id, f"腾讯云API调用失败: {err}")
        raise err
    except Exception as err:
        local_helper.log(request_id, f"PDF转Markdown过程中发生错误: {err}")
        raise err

    local_helper.log(request_id, "pdf2markdown end.")
    return Command(
        update={
            "task_id": resp1.TaskId,
        }
    )
