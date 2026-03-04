import copy
from typing import List, TypedDict, Annotated

from langgraph.runtime import Runtime
from langgraph.types import Command
from pydantic import BaseModel, Field

from ai.agents.base_agent import BaseContext
from ai.agents.interview_analysis_agent.const import ANSWER_EVALUATOR_LLM_GROUP, ANSWER_EVALUATOR_PROMPT
from ai.agents.interview_analysis_agent.states.interview_analysis_state import \
    InterviewQAEvaluate, InterviewQA, InterviewAnalysisOverallState
from utils.helpers.local_storage_helper import LocalStorageHelper
from utils.utils import load_prompt, get_llm, return_llm


class OutputFormat(BaseModel):
    """
    答案检查器输出格式
    """
    evaluations: Annotated[List[InterviewQAEvaluate], ...] = Field(description="评估列表")


def llm_check_answers(request_id: str, local_helper: LocalStorageHelper, questions: List[InterviewQA]) -> List[
    InterviewQAEvaluate]:
    """
    使用 LLM 检查面试答案的质量

    Args:
        request_id: 全局请求ID
        local_helper: 本地存储助手
        questions: 提取的问题列表（JSON格式）

    Returns:
        List[InterviewQAEvaluate]: 答案评估结果列表（JSON格式）

    """
    # 使用 utils 中的帮助函数加载提示模板
    clear_answer_questions = copy.deepcopy(questions)
    for question in clear_answer_questions:
        question.candidate_answer = ""
    need_llm_questions = [q for q in clear_answer_questions if q.type == "Specialization"]
    prompt = load_prompt(ANSWER_EVALUATOR_PROMPT, input=need_llm_questions)

    # 调用LLM进行处理
    local_helper.log(request_id, "answer evaluator wait for llm.")
    llm = get_llm(ANSWER_EVALUATOR_LLM_GROUP)
    llm = llm.with_structured_output(OutputFormat, include_raw=True)
    local_helper.log(request_id, "answer evaluator successfully get llm.")

    response = llm.invoke(prompt)
    return_llm(ANSWER_EVALUATOR_LLM_GROUP)
    local_helper.log(request_id, "answer evaluator successfully return llm.")

    result: OutputFormat = response["parsed"]

    return result.evaluations


def answer_evaluator(state: InterviewAnalysisOverallState, runtime: Runtime[BaseContext]) -> Command:
    """
    答案检查节点，评估面试答案的质量和完整性。
    """
    # 获取问题和转录文本
    request_id = runtime.context.request_id
    local_helper = LocalStorageHelper()

    local_helper.log(request_id, "answer evaluator start.")
    questions = state.extracted_qa
    answer_evaluation = llm_check_answers(request_id, local_helper, questions)

    local_helper.log(request_id, "answer evaluator end.")
    return Command(
        update={
            "answer_evaluations": answer_evaluation
        }
    )
