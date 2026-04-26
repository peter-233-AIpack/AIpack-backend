import logging
from langgraph.runtime import Runtime
from langgraph.types import Command
from ai.agents.base_agent import BaseContext
from ai.agents.paper_translate_agent.states.paper_translate_state import PaperTranslateOverallState
from utils.log.setup import LogHelper

logger = LogHelper.get_logger(__name__)

def translated_aggregator(state: PaperTranslateOverallState, runtime: Runtime[BaseContext]) -> Command:
    """
    翻译聚合节点，按照id顺序拼接翻译后的段落
    
    Args:
        state: 论文翻译状态
        
    Returns:
        Command: 更新状态的命令
    """
    logger.info(f"开始聚合翻译段落, 段落数={len(state.get('translated_paragraphs', []))}", extra=runtime.context.model_dump())

    # 获取翻译后的段落列表
    translated_paragraphs = state.get("translated_paragraphs", [])

    # 生成拼接后的翻译文本
    ## 按照id排序
    sorted_paragraphs = sorted(translated_paragraphs, key=lambda p: p["id"])

    ## 提取内容并按照\n\n拼接
    content_list = [paragraph["content"] for paragraph in sorted_paragraphs]
    translated_text = "\n\n".join(content_list)

    logger.info(f"成功聚合翻译段落, 段落数={len(sorted_paragraphs)}", extra=runtime.context.model_dump())
    return Command(
        update={
            "translated_text": translated_text
        }
    )
