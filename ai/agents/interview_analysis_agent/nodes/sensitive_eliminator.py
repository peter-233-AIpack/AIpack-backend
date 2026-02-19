from langchain_openai import ChatOpenAI
from langgraph.types import Command
from loguru import logger

from ai.agents.interview_analysis_agent.const import SENSITIVE_ELIMINATOR_LLM_GROUP
from ai.agents.interview_analysis_agent.states.interview_analysis_state import InterviewAnalysisState
from utils.helpers.local_storage_helper import LocalStorageHelper
from utils.utils import load_prompt, get_llm, return_llm


def llm_sanitize(requestid: str, local_helper: LocalStorageHelper, raw_transcript: str) -> str:
    """
    使用 LLM 对文本进行 PII 敏感信息检测和替换

    Args:
        raw_transcript: 原始转录文本
        :param requestid:
        :param local_helper:

    Returns:
        str: 经过敏感信息替换的文本
    """
    # 使用 utils 中的帮助函数加载提示模板
    prompt = load_prompt('sensitive_eliminate.md', input=raw_transcript)
    try:
        # 调用LLM进行处理
        local_helper.log(requestid, "sensitive eliminator wait for llm.")
        llm = get_llm(SENSITIVE_ELIMINATOR_LLM_GROUP)
        local_helper.log(requestid, "sensitive eliminator successfully get llm.")

        response = llm.invoke(prompt)
        return_llm(SENSITIVE_ELIMINATOR_LLM_GROUP)
        local_helper.log(requestid, "sensitive eliminator successfully return llm.")

        result = response.content.strip()

        return result

    except Exception as e:
        raise e


def sensitive_eliminator(state: InterviewAnalysisState) -> Command:
    """
    敏感信息 eliminator 节点，将原始文本中的敏感信息替换为占位符。
    """
    requestid = state['_global_request_id']
    local_helper = LocalStorageHelper()
    local_helper.log(requestid, "sensitive_eliminator start.")

    raw_transcript = state["raw_transcript"]
    with_sanitized = state["with_sanitized"]

    if with_sanitized:
        sanitized_transcript = llm_sanitize(raw_transcript)
    else:
        sanitized_transcript = raw_transcript

    local_helper.log(requestid, "sensitive_eliminator end.")
    return Command(
        update={
            "sanitized_transcript": sanitized_transcript
        }
    )
