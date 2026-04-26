import logging

from langgraph.runtime import Runtime
from langgraph.types import Command
from ai.agents.base_agent import BaseContext
from ai.agents.paper_translate_agent.const import TRANSLATER_LLM_GROUP, TRANSLATOR_PROMPT
from ai.agents.paper_translate_agent.states.paper_translate_state import ParagraphWorkerState, Paragraph
from utils.log.setup import LogHelper
from utils.llm.llm_provider import LLMProvider
from utils.misc.msic import load_prompt

logger = LogHelper.get_logger(__name__)

def translator(state: ParagraphWorkerState, runtime: Runtime[BaseContext]) -> Command:
    """
    段落翻译节点，将英文段落翻译为中文

    Args:
        state: 论文翻译状态

    Returns:
        Command: 更新状态的命令
    """
    logger.info(f"开始翻译段落, id={state.get('paragraph', {}).get('id')}", extra=runtime.context.model_dump())

    # 获取当前段落
    paragraph = state.get("paragraph")
    if not paragraph:
        return Command(
            update={
                "translated_paragraphs": []
            }
        )

    # 翻译当前段落
    id = paragraph['id']
    content = paragraph['content']
    prompt = load_prompt(TRANSLATOR_PROMPT, input=paragraph)
    llm = LLMProvider.get_llm(TRANSLATER_LLM_GROUP)
    response = llm.invoke(prompt)

    result = response.content.strip()
    translated_paragraph = result

    logger.info(f"成功翻译段落, id={id}", extra=runtime.context.model_dump())

    # 将翻译结果添加到列表中
    return Command(
        update={
            "translated_paragraphs": [Paragraph(id=id, content=translated_paragraph)]
        }
    )
