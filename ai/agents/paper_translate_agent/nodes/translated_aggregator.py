from langgraph.runtime import Runtime
from langgraph.types import Command

from ai.agents.base_agent import BaseContext
from ai.agents.paper_translate_agent.states.paper_translate_state import PaperTranslateOverallState
from utils.helpers.local_storage_helper import LocalStorageHelper


def generate_translated_text(translated_paragraphs) -> str:
    """
    按照id顺序拼接翻译后的段落，生成完整的翻译文本
    
    Args:
        translated_paragraphs: 翻译后的段落列表，每个元素应包含id和content字段
        
    Returns:
        str: 拼接后的完整翻译文本
    """
    if not translated_paragraphs:
        return ""
    
    # 按照id排序
    sorted_paragraphs = sorted(translated_paragraphs, key=lambda p: p["id"])
    
    # 提取内容并按照\n\n拼接
    content_list = [paragraph["content"] for paragraph in sorted_paragraphs]
    
    return "\n\n".join(content_list)


def translated_aggregator(state: PaperTranslateOverallState, runtime: Runtime[BaseContext]) -> Command:
    """
    翻译聚合节点，按照id顺序拼接翻译后的段落
    
    Args:
        state: 论文翻译状态
        
    Returns:
        Command: 更新状态的命令
    """
    request_id = runtime.context.request_id
    local_helper = LocalStorageHelper()

    local_helper.log(request_id, "translated_aggregator start.")
    
    # 获取翻译后的段落列表
    translated_paragraphs = state.get("translated_paragraphs", [])
    local_helper.log(request_id, f"translated_aggregator, paragraphs count: {len(translated_paragraphs)}")
    
    # 生成拼接后的翻译文本
    translated_text = generate_translated_text(translated_paragraphs)
    
    local_helper.log(request_id, f"translated_aggregator, total length: {len(translated_text)}")
    local_helper.log(request_id, "translated_aggregator end.")
    
    return Command(
        update={
            "translated_text": translated_text
        }
    )