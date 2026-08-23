import logging
from typing import List, TypedDict, Annotated
from langgraph.runtime import Runtime
from langgraph.types import Command
from pydantic import BaseModel, Field

from ai.agents.base_agent import BaseContext
from ai.agents.interview_analysis_agent.const import TRANSCRIBE_FORMATTER_LLM_GROUP, TRANSCRIBE_FORMATTER_PROMPT
from ai.agents.interview_analysis_agent.states.interview_analysis_state import InterviewSentence, \
    InterviewAnalysisOverallState
from utils.log.setup import LogHelper
from utils.llm.llm_provider import LLMProvider
from utils.misc.msic import load_prompt

logger = LogHelper.get_logger(__name__)

class OutputFormat(BaseModel):
    """
    转录格式化器输出格式
    """
    sentences: Annotated[List[InterviewSentence], ...] = Field(description="格式化后的面试对话")


def transcribe_formatter(state: InterviewAnalysisOverallState, runtime: Runtime[BaseContext]) -> Command:
    """
    转录格式化节点，将原始音频转录文本格式化为结构化的面试对话格式。
    """
    logger.info(f"开始格式化转录文本，记录文件COS ID: {state.record_cos_id}", extra=runtime.context.model_dump())

    raw_audio_text = state.transcript

    # 使用 utils 中的帮助函数加载提示模板
    prompt = load_prompt(TRANSCRIBE_FORMATTER_PROMPT, input=raw_audio_text)

    # 调用LLM进行处理
    llm = LLMProvider.get_llm(TRANSCRIBE_FORMATTER_LLM_GROUP)
    llm = llm.with_structured_output(OutputFormat, include_raw=True)

    response = llm.invoke(prompt)

    result: OutputFormat = response["parsed"]
    formatted_transcript = result.sentences

    logger.info(f"转录格式化完成，记录文件COS ID: {state.record_cos_id}", extra=runtime.context.model_dump())

    return Command(
        update={
            "formatted_transcript": formatted_transcript
        }
    )
