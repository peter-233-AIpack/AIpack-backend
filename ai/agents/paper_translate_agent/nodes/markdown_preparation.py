import logging
import os
import zipfile

from langgraph.runtime import Runtime
from langgraph.types import Command

from ai.agents.base_agent import BaseContext
from ai.agents.paper_translate_agent.const import ARCHIVE_MARKDOWN_ZIP_FORMAT, LOCAL_STORAGE_HELPER_TYPE, \
    COS_STORAGE_HELPER_TYPE, DB_STORAGE_HELPER_TYPE, COS_DIRECT_BUCKET_HOSTNAME
from ai.agents.paper_translate_agent.states.paper_translate_state import PaperTranslateOverallState
from utils.cos_storage.base_cos_storage_helper import CosStorageType
from utils.cos_storage.cos_storage_helper_provider import CosStorageHelperProvider
from utils.db_storage.base_db_storage_helper import Bool
from utils.db_storage.db_storage_helper_provider import DbStorageHelperProvider
from utils.log.setup import LogHelper
from utils.local_storage.base_local_storage_helper import LocalStorageType
from utils.local_storage.local_storage_helper_provider import LocalStorageHelperProvider
from utils.misc.msic import get_uuid, parse_filepath

logger = LogHelper.get_logger(__name__)


def unzip_zip(zip_path: str, extract_to: str):
    """
    解压ZIP文件到指定目录

    Args:
        zip_path: ZIP文件的路径
        extract_to: 解压到的目录路径
    """
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        zip_ref.extractall(extract_to)


def parse_zip_structure(extract_to: str) -> tuple[str, str]:
    """
    解析ZIP文件的结构，
    返回第一个Markdown文件的路径和images目录的路径

    Args:
        extract_to: 解压到的目录路径

    Returns:
        str: 第一个Markdown文件的路径
    """
    md_path, image_dir = None, None
    for root, dirs, files in os.walk(extract_to):
        for file in files:
            if file.endswith(".md"):
                md_path = os.path.join(root, file)
        if "images" in dirs:
            image_dir = os.path.join(root, "images")

        if md_path is not None and image_dir is not None:
            break

    if md_path is None:
        raise FileNotFoundError("未找到Markdown文件")
    if image_dir is None:
        raise FileNotFoundError("未找到images目录")

    return md_path, image_dir


def markdown_preparation(state: PaperTranslateOverallState, runtime: Runtime[BaseContext]) -> Command:
    """
    下载markdown.zip，并做进一步处理，便于后续文本使用

    Args:
        state: 论文翻译状态

    Returns:
        Command: 更新状态的命令
    """
    logger.info(f"开始处理markdown.zip文件", extra=runtime.context.model_dump())

    user_id = runtime.context.user_id
    ai_name = runtime.context.ai_name
    request_id = runtime.context.request_id
    local_helper = LocalStorageHelperProvider.get_helper(LOCAL_STORAGE_HELPER_TYPE)
    cos_helper = CosStorageHelperProvider.get_helper(COS_STORAGE_HELPER_TYPE)
    db_helper = DbStorageHelperProvider.get_helper(DB_STORAGE_HELPER_TYPE)

    logger.info(f"开始从COS下载markdown.zip文件", extra=runtime.context.model_dump())
    # 从COS下载markdown.zip
    cos_zip_filename = ARCHIVE_MARKDOWN_ZIP_FORMAT.format(request_id=request_id)
    tmp_zip_filename = f"{get_uuid()}.tmp"
    local_zip_path = local_helper.get_local_path(LocalStorageType.TMP, tmp_zip_filename)
    cos_helper.download(CosStorageType.ARCHIVE, user_id, ai_name, cos_zip_filename, local_zip_path)
    logger.info(f"markdown.zip文件下载完成，路径为{local_zip_path}", extra=runtime.context.model_dump())

    logger.info(f"开始解压markdown.zip文件", extra=runtime.context.model_dump())
    # 解压zip文件, 并提取markdown路径和images目录路径
    extract_to_dirname = f"{get_uuid()}"
    extract_to = local_helper.get_local_path(LocalStorageType.TMP, extract_to_dirname)
    unzip_zip(local_zip_path, extract_to)
    md_path, image_dir = parse_zip_structure(extract_to)
    logger.info(f"markdown.zip文件解压完成，Markdown路径为{md_path}，images目录路径为{image_dir}", extra=runtime.context.model_dump())

    # 上传所有images的图片到COS Public，并替换markdown中的文本
    logger.info(f"开始上传images目录中的图片到COS Public", extra=runtime.context.model_dump())
    markdown_content = ""
    with open(md_path, 'r', encoding='utf-8') as md_file:
        markdown_content = md_file.read()
    ## 提取所有图片的绝对路径
    all_images_path: list[str] = list()
    for image_file in os.listdir(image_dir):
        image_path = os.path.join(image_dir, image_file)
        if os.path.isfile(image_path):
            all_images_path.append(image_path)
    ## 构建替换词典，['images/79b3...-image.png': 'https://a67....png']
    replace_dict: dict[str, str] = dict()
    for image_path in all_images_path:
        ### 先上传图片到COS并保存到数据库
        _, basename, suffix = parse_filepath(image_path)
        local_filename = f"{basename}{suffix}"
        cos_filename = f"{get_uuid()}{suffix}"
        cos_helper.store(CosStorageType.DIRECT, user_id, ai_name, cos_filename, data_local_path=image_path)
        db_helper.create_file(user_id, local_filename, cos_filename, Bool.TRUE)

        ### 把替换的值保存到替换词典
        old_md_url = f"images/{basename}{suffix}"
        new_md_url = cos_helper.get_url(CosStorageType.DIRECT, user_id, ai_name, cos_filename,
                                        hostname=COS_DIRECT_BUCKET_HOSTNAME)
        replace_dict[old_md_url] = new_md_url
        logger.info(f"图片{image_path}上传完成，COS路径为{new_md_url}", extra=runtime.context.model_dump())
    logger.info(f"所有图片上传完成，开始执行替换", extra=runtime.context.model_dump())

    ## 执行替换
    for old_url, new_url in replace_dict.items():
        markdown_content = markdown_content.replace(old_url, new_url)
    logger.info(f"所有图片替换完成", extra=runtime.context.model_dump())

    ## 删除所有临时目录
    logger.info(f"开始删除所有临时目录", extra=runtime.context.model_dump())
    local_helper.delete(LocalStorageType.TMP, tmp_zip_filename)
    local_helper.delete(LocalStorageType.TMP, extract_to_dirname, no_child_require=False)
    logger.info(f"所有临时目录删除完成", extra=runtime.context.model_dump())

    return Command(
        update={
            "markdown_content": markdown_content,
        }
    )
