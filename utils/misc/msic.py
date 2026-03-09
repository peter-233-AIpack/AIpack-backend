import json
import os
import shutil
import uuid
from pathlib import Path
from typing import Type, get_type_hints
from jinja2 import Environment, FileSystemLoader
from pydantic import BaseModel
from utils.misc.const import TypeDictT


def load_prompt(template_name: str, **kwargs) -> str:
    """
    加载并渲染提示模板

    Args:
        template_name: 模板文件名（如 'sensitive_eliminate.md'）
        **kwargs: 传递给模板的变量

    Returns:
        str: 渲染后的提示内容

    """
    try:
        # 设置模板目录路径（相对于backend目录）
        prompt_dir = os.path.join('resources', 'prompt')

        # 创建 Jinja2 环境
        env = Environment(
            loader=FileSystemLoader(prompt_dir),
            autoescape=False,
            trim_blocks=True,
            lstrip_blocks=True
        )

        # 加载并渲染模板
        template = env.get_template(template_name)
        return template.render(**kwargs)

    except Exception as e:
        raise RuntimeError(f"加载提示模板失败: {template_name}, 错误: {e}")


def get_uuid() -> str:
    """
    生成一个唯一的UUID字符串

    Returns:
        str: 唯一的UUID字符串

    """
    return uuid.uuid4().hex


def parse_filepath(filepath: str) -> tuple[str, str, str]:
    """
    解析一个文件路径，返回基础目录、文件名和后缀

    Args:
        filepath: 要解析的文件路径

    Returns:
        元组 (base_dir, filename, suffix)

    """
    p = Path(filepath)

    base_dir = str(p.parent)
    filename = p.name

    # 处理多个后缀（例如 .tar.gz）
    suffixes = ''.join(p.suffixes)

    # 从文件名中移除后缀以获取基础名称
    if suffixes:
        filename = filename[:-len(suffixes)]

    return base_dir, filename, suffixes


def safe_remove_local(base_dir: str, fpath: str) -> None:
    """
    删除解压目录

    Args:
        base_dir: 基础目录路径
        fpath: 要删除的文件/目录路径

    """
    # 检查路径是否在基础目录下
    if not fpath.startswith(base_dir):
        raise ValueError(f"文件路径 {fpath} 不在基础目录 {base_dir} 下")

    if not os.path.exists(fpath):
        raise ValueError(f"文件路径 {fpath} 不存在")

    if os.path.isdir(fpath):
        shutil.rmtree(fpath)
    else:
        os.remove(fpath)


def make_typedict(cls: Type[TypeDictT], **kargs) -> TypeDictT:
    """
    用参数填充，其余值全部设置为None

    Args:
        cls: 要填充的类
        **kargs: 要填充的参数

    Returns:
        填充后的类实例

    """
    hints = get_type_hints(cls)
    fill_args = {
        k: None if k not in kargs else kargs[k] for k in hints
    }
    return cls(**fill_args)


class SmartEncoder(json.JSONEncoder):
    """
    自定义JSON编码器，支持Pydantic模型、namedtuple等
    """

    def default(self, obj):
        if isinstance(obj, BaseModel):
            return obj.model_dump(mode="json")  # handles datetime, UUID, etc.
        if hasattr(obj, "_asdict"):  # namedtuple
            return obj._asdict()
        return super().default(obj)
