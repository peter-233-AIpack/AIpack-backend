from typing import List, TypedDict, Annotated
from langgraph.runtime import Runtime
from langgraph.types import Command
from pydantic import BaseModel, Field

from ai.agents.base_agent import BaseContext
from ai.agents.interview_analysis_agent.const import TRANSCRIBE_FORMATTER_LLM_GROUP, TRANSCRIBE_FORMATTER_PROMPT
from ai.agents.interview_analysis_agent.states.interview_analysis_state import InterviewSentence, \
    InterviewAnalysisOverallState
from utils.helpers.local_storage_helper import LocalStorageHelper
from utils.utils import load_prompt, get_llm, return_llm


class OutputFormat(BaseModel):
    """
    转录格式化器输出格式
    """
    sentences: Annotated[List[InterviewSentence], ...] = Field(description="格式化后的面试对话")


def llm_format_transcript(request_id: str, local_helper: LocalStorageHelper, polished_transcript: str) -> List[
    InterviewSentence]:
    """
    使用 LLM 将原始音频转录文本格式化为结构化的面试对话格式

    Args:
        polished_transcript: 原始音频转录文本

    Returns:
        str: 格式化后的JSON数组格式对话
    """
    # 使用 utils 中的帮助函数加载提示模板
    prompt = load_prompt(TRANSCRIBE_FORMATTER_PROMPT, input=polished_transcript)

    # 调用LLM进行处理
    local_helper.log(request_id, "transcribe formatter wait for llm.")
    llm = get_llm(TRANSCRIBE_FORMATTER_LLM_GROUP)
    local_helper.log(request_id, "transcribe formatter successfully get llm.")
    llm = llm.with_structured_output(OutputFormat, include_raw=True)

    response = llm.invoke(prompt)
    return_llm(TRANSCRIBE_FORMATTER_LLM_GROUP)
    local_helper.log(request_id, "transcribe formatter successfully return llm.")

    result: OutputFormat = response["parsed"]
    return result.sentences


def transcribe_formatter(state: InterviewAnalysisOverallState, runtime: Runtime[BaseContext]) -> Command:
    """
    转录格式化节点，将原始音频转录文本格式化为结构化的面试对话格式。
    """
    request_id = runtime.context.request_id
    local_helper = LocalStorageHelper()

    local_helper.log(request_id, "transcribe_formatter start.")
    raw_audio_text = state.transcript
    formatted_transcript = llm_format_transcript(request_id, local_helper, raw_audio_text)
    local_helper.log(request_id, "transcribe_formatter end.")

    return Command(
        update={
            "formatted_transcript": formatted_transcript
        }
    )
