import json
import os
import shutil
import uuid
from typing import Type, get_type_hints
from jinja2 import Environment, FileSystemLoader
from langgraph.checkpoint.base import BaseCheckpointSaver
from pydantic import BaseModel

from utils.checkpoint_saver_pool import CheckpointSaverPool
from utils.const import TypeDictT
from utils.helpers.settings import internal_settings, load_config
from utils.llm_call_pool import LLMPool
from langchain_core.language_models import BaseChatModel
from pathlib import Path

settings = internal_settings


def load_prompt(template_name: str, **kwargs) -> str:
    """
    加载并渲染提示模板
    
    Args:
        template_name: 模板文件名（如 'sensitive_eliminate.md'）
        **kwargs: 传递给模板的变量
        
    Returns:
        str: 渲染后的提示内容
        
    Example:
        >>> # 简单使用，无变量
        >>> prompt = load_prompt('sensitive_eliminate.md')
        
        >>> # 带变量的使用
        >>> prompt = load_prompt('question_extract.md', 
        ...                     interview_type='技术面试',
        ...                     language='中文')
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


llm_pool = LLMPool(load_config())


def get_llm(group_name: str, panic: bool = True) -> BaseChatModel | None:
    llm = llm_pool.get_base_llm(group_name)
    if panic and llm is None:
        raise RuntimeError(f"未找到LLM组: {group_name}")
    return llm


def return_llm(group_name: str) -> None:
    llm_pool.release_base_llm(group_name)


saver_pool = CheckpointSaverPool(load_config())


def get_saver(group_name: str, panic: bool = True) -> BaseCheckpointSaver | None:
    saver = saver_pool.get_saver(group_name)
    if panic and saver is None:
        raise RuntimeError(f"未找到Checkpoint Saver组: {group_name}")
    return saver


def get_uuid() -> str:
    return uuid.uuid4().hex


def parse_filepath(filepath: str) -> tuple[str, str, str]:
    """
    Parse a filepath into base_dir, filename, and suffix.

    Args:
        filepath: The full path to parse

    Returns:
        tuple of (base_dir, filename, suffix)
    """
    p = Path(filepath)

    base_dir = str(p.parent)
    filename = p.name

    # Handle multiple suffixes (e.g., .tar.gz)
    suffixes = ''.join(p.suffixes)

    # Remove suffixes from filename to get the base name
    if suffixes:
        filename = filename[:-len(suffixes)]

    return base_dir, filename, suffixes


def safe_remove_local(base_dir: str, fpath: str):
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
        cls:
        **kargs:

    Returns:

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
