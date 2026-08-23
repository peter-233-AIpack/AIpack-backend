import copy
import logging
from typing import List, Annotated
from langgraph.runtime import Runtime
from langgraph.types import Command
from pydantic import BaseModel, Field
from ai.agents.base_agent import BaseContext
from ai.agents.interview_analysis_agent.const import ANSWER_EVALUATOR_LLM_GROUP, ANSWER_EVALUATOR_PROMPT
from ai.agents.interview_analysis_agent.states.interview_analysis_state import \
    InterviewQAEvaluate, InterviewAnalysisOverallState
from utils.log.setup import LogHelper
from utils.llm.llm_provider import LLMProvider
from utils.misc.msic import load_prompt

logger = LogHelper.get_logger(__name__)


class OutputFormat(BaseModel):
    """
    答案检查器输出格式
    """
    evaluations: Annotated[List[InterviewQAEvaluate], ...] = Field(description="评估列表")


def answer_evaluator(state: InterviewAnalysisOverallState, runtime: Runtime[BaseContext]) -> Command:
    """
    答案检查节点，评估面试答案的质量和完整性。
    """
    # 获取问题和转录文本
    logger.info(f"开始评估面试答案，问题数量: {len(state.extracted_qa)}", extra=runtime.context.model_dump())

    questions = state.extracted_qa
    clear_answer_questions = copy.deepcopy(questions)
    for question in clear_answer_questions:
        question.candidate_answer = ""
    need_llm_questions = [q for q in clear_answer_questions if q.type == "Specialization"]
    prompt = load_prompt(ANSWER_EVALUATOR_PROMPT, input=need_llm_questions)

    # 调用LLM进行处理
    llm = LLMProvider.get_llm(ANSWER_EVALUATOR_LLM_GROUP)
    llm = llm.with_structured_output(OutputFormat, include_raw=True)
    response = llm.invoke(prompt)
    result: OutputFormat = response["parsed"]
    answer_evaluation = result.evaluations
    logger.info(f"面试答案评估完成", extra=runtime.context.model_dump())

    return Command(
        update={
            "answer_evaluations": answer_evaluation
        }
    )
