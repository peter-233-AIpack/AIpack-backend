import os
import shutil
import uuid
from typing import Tuple, Any
import dotenv
import yaml
from jedi.inference.gradual.typing import TypedDict
from jinja2 import Environment, FileSystemLoader, Template
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph.state import CompiledStateGraph
from loguru import logger
from utils.checkpoint_saver_pool import CheckpointSaverPool
from utils.helpers.settings import internal_settings, load_config
from utils.llm_call_pool import LLMPool
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
from langchain_core.language_models import BaseChatModel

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


def agent_invoke(agent: CompiledStateGraph, state: TypedDict, checkpoint_id: str = None, checkpoint_ns: str = None,
                 thread_id: str = None, config: dict = None) -> Tuple[TypedDict, dict]:
    """
    调用LangGraph代理执行一次状态更新
    :param thread_id: 线程ID，用于状态管理
    :param checkpoint_ns: 检查点命名空间，用于状态管理
    :param checkpoint_id: 检查点ID，用于状态管理
    :param config: 配置字典，用于传递额外参数
    :param agent: LangGraph代理
    :param state: 输入状态字典
    :return: 输出状态字典和输出配置字典
    """
    if config is None:
        config = {
            "configurable": {
                "thread_id": None,
                "checkpoint_id": None,
                "checkpoint_ns": None,
            }
        }

    # 初始化配置
    if thread_id is not None:
        config["configurable"]["thread_id"] = thread_id

    if checkpoint_id is not None:
        config["configurable"]["checkpoint_id"] = checkpoint_id

    if checkpoint_ns is not None:
        config["configurable"]["checkpoint_ns"] = checkpoint_ns

    # 补全配置
    if config["configurable"].get("thread_id", None) is None:
        config["configurable"]["thread_id"] = str(uuid.uuid4())
        logger.info(f"thread_id: {config['configurable']['thread_id']}")
    if config["configurable"].get("checkpoint_id", None) is not None:
        state = None

    # 执行代理调用
    res = agent.invoke(
        state,
        config,
        durability='sync',
    )
    return res, config


def agent_history(agent: CompiledStateGraph, checkpoint_id: str = None, checkpoint_ns: str = None,
                  thread_id: str = None, config: dict = None) -> list:
    """
    获取LangGraph代理的状态历史记录
    :param thread_id:
    :param agent: LangGraph代理
    :param config: 配置字典，必须包含线程ID
    :return: 状态历史记录列表
    """
    if config is None:
        config = {
            "configurable": {
                "thread_id": None,
                "checkpoint_id": None,
                "checkpoint_ns": None,
            }
        }

    # 初始化配置
    if thread_id is not None:
        config["configurable"]["thread_id"] = thread_id

    if checkpoint_id is not None:
        config["configurable"]["checkpoint_id"] = checkpoint_id

    if checkpoint_ns is not None:
        config["configurable"]["checkpoint_ns"] = checkpoint_ns

    res = agent.get_state_history(config)
    return list(res)


def agent_graph(agent: CompiledStateGraph):
    # 显示代理
    TMP_ROOT = settings.tmp_root

    mermaid_code = agent.get_graph(xray=True).draw_mermaid_png()
    with open(f"{TMP_ROOT}/graph.jpg", "wb") as f:
        f.write(mermaid_code)
    img = mpimg.imread(f"{TMP_ROOT}/graph.jpg")
    plt.figure(figsize=(10, 8), dpi=1000)
    plt.imshow(img)
    plt.axis('off')
    plt.show()


def get_uuid() -> str:
    return uuid.uuid4().hex


from pathlib import Path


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
