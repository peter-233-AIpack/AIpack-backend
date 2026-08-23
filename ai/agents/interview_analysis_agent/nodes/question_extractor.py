import logging
from typing import List, Annotated
from langgraph.runtime import Runtime
from langgraph.types import Command
from pydantic import BaseModel, Field
from ai.agents.base_agent import BaseContext
from ai.agents.interview_analysis_agent.const import QUESTION_EXTRACTOR_LLM_GROUP, QUESTION_EXTRACTOR_PROMPT
from ai.agents.interview_analysis_agent.states.interview_analysis_state import InterviewQA, \
    InterviewAnalysisOverallState
from utils.log.setup import LogHelper
from utils.llm.llm_provider import LLMProvider
from utils.misc.msic import load_prompt

logger = LogHelper.get_logger(__name__)

class OutputFormat(BaseModel):
    """
    问题提取器输出格式
    """
    questions: Annotated[List[InterviewQA], ...] = Field(description="问题列表")


def question_extractor(state: InterviewAnalysisOverallState, runtime: Runtime[BaseContext]) -> Command:
    """
    问题提取节点，从格式化的面试对话中提取面试问题。
    """
    logger.info(f"开始问题提取", extra=runtime.context.model_dump())

    # 使用格式化后的转录文本，如果不存在则使用原始转录文本
    transcript = state.formatted_transcript

    prompt = load_prompt(QUESTION_EXTRACTOR_PROMPT, input=transcript)

    # 调用LLM进行处理
    llm = LLMProvider.get_llm(QUESTION_EXTRACTOR_LLM_GROUP)
    llm = llm.with_structured_output(OutputFormat, include_raw=True)
    response = llm.invoke(prompt)
    result: OutputFormat = response["parsed"]
    extracted_questions = result.questions

    logger.info(f"问题提取完成，提取问题数量: {len(extracted_questions)}", extra=runtime.context.model_dump())

    return Command(
        update={
            "extracted_qa": extracted_questions
        }
    )
