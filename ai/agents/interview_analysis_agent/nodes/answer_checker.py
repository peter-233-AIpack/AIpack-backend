import copy
from typing import List, TypedDict, Annotated

from langchain_openai import ChatOpenAI
from langgraph.types import Command
from loguru import logger

from ai.agents.interview_analysis_agent.const import ANSWER_CHECKER_LLM_GROUP
from ai.agents.interview_analysis_agent.states.interview_analysis_state import InterviewAnalysisState, \
    InterviewQAEvaluate, InterviewQA
from utils.helpers.local_storage_helper import LocalStorageHelper
from utils.utils import load_prompt, get_llm, return_llm


class OutputFormat(TypedDict):
    """
    答案检查器输出格式
    """
    evaluations: Annotated[List[InterviewQAEvaluate], ..., "评估列表"]


def llm_check_answers(requestid: str, local_helper: LocalStorageHelper, questions: List[InterviewQA]) -> List[InterviewQAEvaluate]:
    """
    使用 LLM 检查面试答案的质量

    Args:
        questions: 提取的问题列表（JSON格式）
        transcript: 面试对话文本

    Returns:
        str: 答案评估结果（JSON格式）
        :param requestid:
        :param local_helper:
    """
    # 使用 utils 中的帮助函数加载提示模板
    clear_answer_questions = copy.deepcopy(questions)
    for question in clear_answer_questions:
        question["candidate_answer"] = None
    need_llm_questions = [q for q in clear_answer_questions if q["type"] == "Specialization"]
    prompt = load_prompt('answer_check.md', input=need_llm_questions)

    # 调用LLM进行处理
    local_helper.log(requestid, "answer checker wait for llm.")
    llm = get_llm(ANSWER_CHECKER_LLM_GROUP)
    llm = llm.with_structured_output(OutputFormat, include_raw=True)
    local_helper.log(requestid, "answer checker successfully get llm.")

    response = llm.invoke(prompt)
    return_llm(ANSWER_CHECKER_LLM_GROUP)
    local_helper.log(requestid, "answer checker successfully return llm.")

    result = response["parsed"]["evaluations"]

    return result


def answer_checker(state: InterviewAnalysisState) -> Command:
    """
    答案检查节点，评估面试答案的质量和完整性。
    """
    # 获取问题和转录文本
    requestid = state['_global_request_id']
    local_helper = LocalStorageHelper()

    local_helper.log(requestid, "answer_checker start.")
    questions = state.get("polished_qa")
    answer_evaluation = llm_check_answers(requestid, local_helper,questions)

    local_helper.log(requestid, "answer_checker end.")
    return Command(
        update={
            "answer_evaluations": answer_evaluation
        }
    )
