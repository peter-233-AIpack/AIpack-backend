from typing import List, TypedDict, Annotated

from langchain_openai import ChatOpenAI
from langgraph.types import Command
from loguru import logger

from ai.agents.interview_analysis_agent.const import TRANSCRIBE_FORMATTER_LLM_GROUP
from ai.agents.interview_analysis_agent.states.interview_analysis_state import InterviewAnalysisState, InterviewSentence
from utils.helpers.local_storage_helper import LocalStorageHelper
from utils.utils import load_prompt, get_llm, return_llm


class OutputFormat(TypedDict):
    """
    转录格式化器输出格式
    """
    sentences: Annotated[List[InterviewSentence], ..., "对话句子列表"]


def llm_format_transcript(requestid: str, local_helper: LocalStorageHelper, polished_transcript: str) -> List[InterviewSentence]:
    """
    使用 LLM 将原始音频转录文本格式化为结构化的面试对话格式

    Args:
        polished_transcript: 原始音频转录文本

    Returns:
        str: 格式化后的JSON数组格式对话
    """
    # 使用 utils 中的帮助函数加载提示模板
    prompt = load_prompt('transcribe_format.md', input=polished_transcript)

    # 调用LLM进行处理
    local_helper.log(requestid, "transcribe formatter wait for llm.")
    llm = get_llm(TRANSCRIBE_FORMATTER_LLM_GROUP)
    local_helper.log(requestid, "transcribe formatter successfully get llm.")
    llm = llm.with_structured_output(OutputFormat, include_raw=True)

    response = llm.invoke(prompt)
    return_llm(TRANSCRIBE_FORMATTER_LLM_GROUP)
    local_helper.log(requestid, "transcribe formatter successfully return llm.")

    result = response["parsed"]["sentences"]

    return result


def transcribe_formatter(state: InterviewAnalysisState) -> Command:
    """
    转录格式化节点，将原始音频转录文本格式化为结构化的面试对话格式。
    """
    requestid = state['_global_request_id']
    local_helper = LocalStorageHelper()

    local_helper.log(requestid, "transcribe_formatter start.")
    raw_audio_text = state.get("polished_transcript")
    formatted_transcript = llm_format_transcript(requestid, local_helper, raw_audio_text)
    local_helper.log(requestid, "transcribe_formatter end.")

    return Command(
        update={
            "formatted_transcript": formatted_transcript
        }
    )
