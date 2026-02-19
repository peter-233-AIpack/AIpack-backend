from typing import List, TypedDict, Annotated

from langchain_openai import ChatOpenAI
from langgraph.types import Command
from loguru import logger

from ai.agents.interview_analysis_agent.const import QUESTION_EXTRACTOR_LLM_GROUP
from ai.agents.interview_analysis_agent.states.interview_analysis_state import InterviewAnalysisState, InterviewQA, \
    InterviewSentence
from utils.helpers.local_storage_helper import LocalStorageHelper
from utils.utils import load_prompt, get_llm, return_llm


class OutputFormat(TypedDict):
    """
    问题提取器输出格式
    """
    questions: Annotated[List[InterviewQA], ..., "问题列表"]


def llm_extract_questions(requestid: str, local_helper: LocalStorageHelper, transcript: List[InterviewSentence]) -> \
        List[InterviewQA]:
    """
    使用 LLM 从面试对话中提取面试问题

    Args:
        transcript: 格式化的面试对话文本

    Returns:
        str: 提取的问题列表（JSON格式）
        :param requestid:
        :param local_helper:
    """
    # 使用 utils 中的帮助函数加载提示模板
    prompt = load_prompt('question_extract.md', input=transcript)

    # 调用LLM进行处理
    local_helper.log(requestid, "question extractor wait for llm.")
    llm = get_llm(QUESTION_EXTRACTOR_LLM_GROUP)
    llm = llm.with_structured_output(OutputFormat, include_raw=True)
    local_helper.log(requestid, "question extractor successfully get llm.")

    response = llm.invoke(prompt)
    return_llm(QUESTION_EXTRACTOR_LLM_GROUP)
    local_helper.log(requestid, "question extractor successfully return llm.")

    result = response["parsed"]["questions"]

    return result


def question_extractor(state: InterviewAnalysisState) -> Command:
    """
    问题提取节点，从格式化的面试对话中提取面试问题。
    """
    # 使用格式化后的转录文本，如果不存在则使用原始转录文本
    requestid = state['_global_request_id']
    local_helper = LocalStorageHelper()

    local_helper.log(requestid, "question_extractor start.")
    transcript = state.get("formatted_transcript")

    extracted_questions = llm_extract_questions(requestid, local_helper, transcript)

    local_helper.log(requestid, "question_extractor end.")
    return Command(
        update={
            "polished_qa": extracted_questions
        }
    )
