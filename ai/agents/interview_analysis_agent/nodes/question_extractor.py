from typing import List, TypedDict, Annotated

from langgraph.runtime import Runtime
from langgraph.types import Command
from pydantic import BaseModel, Field

from ai.agents.base_agent import BaseContext
from ai.agents.interview_analysis_agent.const import QUESTION_EXTRACTOR_LLM_GROUP, QUESTION_EXTRACTOR_PROMPT
from ai.agents.interview_analysis_agent.states.interview_analysis_state import InterviewQA, InterviewSentence, \
    InterviewAnalysisOverallState
from utils.helpers.local_storage_helper import LocalStorageHelper
from utils.utils import load_prompt, get_llm, return_llm


class OutputFormat(BaseModel):
    """
    问题提取器输出格式
    """
    questions: Annotated[List[InterviewQA], ...] = Field(description="问题列表")


def llm_extract_questions(
        request_id: str,
        local_helper: LocalStorageHelper,
        transcript: List[InterviewSentence]) -> List[InterviewQA]:
    """
    使用 LLM 从面试对话中提取面试问题

    Args:
        request_id:  请求ID
        local_helper: 本地存储帮助器
        transcript:  格式化的面试对话文本

    Returns:
        List[InterviewQA]: 提取的问题列表

    """
    # 使用 utils 中的帮助函数加载提示模板
    prompt = load_prompt(QUESTION_EXTRACTOR_PROMPT, input=transcript)

    # 调用LLM进行处理
    local_helper.log(request_id, "question extractor wait for llm.")
    llm = get_llm(QUESTION_EXTRACTOR_LLM_GROUP)
    llm = llm.with_structured_output(OutputFormat, include_raw=True)
    local_helper.log(request_id, "question extractor successfully get llm.")

    response = llm.invoke(prompt)
    return_llm(QUESTION_EXTRACTOR_LLM_GROUP)
    local_helper.log(request_id, "question extractor successfully return llm.")

    result: OutputFormat = response["parsed"]
    return result.questions


def question_extractor(state: InterviewAnalysisOverallState, runtime: Runtime[BaseContext]) -> Command:
    """
    问题提取节点，从格式化的面试对话中提取面试问题。
    """
    # 使用格式化后的转录文本，如果不存在则使用原始转录文本
    request_id = runtime.context.request_id
    local_helper = LocalStorageHelper()

    local_helper.log(request_id, "question_extractor start.")
    transcript = state.formatted_transcript

    extracted_questions = llm_extract_questions(request_id, local_helper, transcript)

    local_helper.log(request_id, "question_extractor end.")
    return Command(
        update={
            "extracted_qa": extracted_questions
        }
    )
