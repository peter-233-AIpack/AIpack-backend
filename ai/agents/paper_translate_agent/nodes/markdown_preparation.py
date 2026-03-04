import os
import zipfile

from langgraph.runtime import Runtime
from langgraph.types import Command

from ai.agents.base_agent import BaseContext
from ai.agents.paper_translate_agent.const import ARCHIVE_MARKDOWN_ZIP_FORMAT
from ai.agents.paper_translate_agent.states.paper_translate_state import PaperTranslateOverallState
from utils.helpers.cos_storage_helper import CosStorageHelper, TencentCloudRegion, CosStorageType
from utils.helpers.db_storage_helper import DBStorageHelper, Bool
from utils.helpers.local_storage_helper import LocalStorageHelper, LocalStorageType
from utils.utils import get_uuid, parse_filepath, safe_remove_local, settings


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

    user_id = runtime.context.user_id
    ai_name = runtime.context.ai_name
    request_id = runtime.context.request_id
    local_helper = LocalStorageHelper()
    cos_helper = CosStorageHelper(TencentCloudRegion.AP_BEIJING)
    db_helper = DBStorageHelper()
    tmp_root = settings.tmp_root

    local_helper.log(request_id, f"markdown_preparation start.")

    # 从COS下载markdown.zip
    cos_zip_filename = ARCHIVE_MARKDOWN_ZIP_FORMAT.format(request_id=request_id)
    tmp_zip_filename = f"{get_uuid()}.tmp"
    local_zip_path = local_helper.get_local_path(LocalStorageType.TMP, tmp_zip_filename)
    cos_helper.download(CosStorageType.ARCHIVE, user_id, ai_name, cos_zip_filename, local_zip_path)
    local_helper.log(request_id, f"markdown zip download success.")

    # 解压zip文件, 并提取markdown路径和images目录路径
    extract_to_dirname = f"{get_uuid()}"
    extract_to = local_helper.get_local_path(LocalStorageType.TMP, extract_to_dirname)
    unzip_zip(local_zip_path, extract_to)
    md_path, image_dir = parse_zip_structure(extract_to)
    local_helper.log(request_id, f"markdown zip extract success. md_path: {md_path}, image_dir: {image_dir}")

    # 上传所有images的图片到COS Public，并替换markdown中的文本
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
        with open(image_path, 'rb') as image_file:
            image_content = image_file.read()

        ### 先上传图片到COS并保存到数据库
        _, basename, suffix = parse_filepath(image_path)
        local_filename = f"{basename}{suffix}"
        cos_filename = f"{get_uuid()}{suffix}"
        cos_helper.store(CosStorageType.DIRECT, user_id, ai_name, cos_filename, data=image_content)
        db_helper.create_file(user_id, local_filename, cos_filename, Bool.TRUE.value)

        ### 把替换的值保存到替换词典
        old_md_url = f"images/{basename}{suffix}"
        new_md_url = cos_helper.get_direct_url(cos_filename)
        replace_dict[old_md_url] = new_md_url

    local_helper.log(request_id, f"markdown image upload success.")

    ## 执行替换
    for old_url, new_url in replace_dict.items():
        markdown_content = markdown_content.replace(old_url, new_url)
    local_helper.log(request_id, f"markdown image replace success.")

    ## 删除所有临时目录
    safe_remove_local(tmp_root, local_zip_path)
    safe_remove_local(tmp_root, extract_to)
    local_helper.log(request_id, f"markdown preparation temp dir remove success.")

    return Command(
        update={
            "markdown_content": markdown_content,
        }
    )
