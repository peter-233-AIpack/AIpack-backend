import logging

from langgraph.runtime import Runtime
from langgraph.types import Command

from ai.agents.base_agent import BaseContext
from ai.agents.paper_translate_agent.const import TRANSLATER_LLM_GROUP, TRANSLATOR_PROMPT
from ai.agents.paper_translate_agent.states.paper_translate_state import ParagraphWorkerState, Paragraph
from utils.helpers.local_storage_helper import LocalStorageHelper
from utils.utils import load_prompt, get_llm, return_llm


def llm_translate_paragraph(paragraph: str, request_id: str, local_helper: LocalStorageHelper) -> str:
    """
    使用 LLM 将英文段落翻译为中文

    Args:
        paragraph: 要翻译的英文段落

    Returns:
        str: 翻译后的中文段落
    """
    # 使用 utils 中的帮助函数加载提示模板
    prompt = load_prompt(TRANSLATOR_PROMPT, input=paragraph)

    try:
        # 调用LLM进行处理
        local_helper.log(request_id, "translater wait for llm.")
        llm = get_llm(TRANSLATER_LLM_GROUP)
        local_helper.log(request_id, "translater successfully get llm.")

        response = llm.invoke(prompt)
        return_llm(TRANSLATER_LLM_GROUP)
        local_helper.log(request_id, "translater successfully return llm.")

        result = response.content.strip()

        return result

    except Exception as e:
        raise RuntimeError(f"Translation failed: {e}")


def translator(state: ParagraphWorkerState, runtime: Runtime[BaseContext]) -> Command:
    """
    段落翻译节点，将英文段落翻译为中文

    Args:
        state: 论文翻译状态

    Returns:
        Command: 更新状态的命令
    """
    request_id = runtime.context.request_id
    local_helper = LocalStorageHelper()

    local_helper.log(request_id, "translater start.")

    # 获取当前段落
    paragraph = state.get("paragraph")
    if not paragraph:
        local_helper.log(request_id, "paragraph is required", logging.ERROR)
        local_helper.log(request_id, "translater end with error.")
        return Command(
            update={
                "translated_paragraphs": []
            }
        )

    # 翻译当前段落
    id = paragraph['id']
    content = paragraph['content']
    translated_paragraph = llm_translate_paragraph(content, request_id, local_helper)

    # 将翻译结果添加到列表中
    local_helper.log(request_id, f"Translated paragraph, length: {len(translated_paragraph)}")
    local_helper.log(request_id, "translater end.")

    return Command(
        update={
            "translated_paragraphs": [Paragraph(id=id, content=translated_paragraph)]
        }
    )
