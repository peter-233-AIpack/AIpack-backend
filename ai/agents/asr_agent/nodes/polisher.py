import logging

from langgraph.types import Command

from ai.agents.asr_agent.const import TRANSCRIBE_POLISH_LLM_GROUP, TRANSCRIBE_POLISH_PROMPT_PATH
from ai.agents.asr_agent.state.asr_state import PolishWorkerState, Segment
from utils.log.setup import LogHelper
from utils.llm.llm_provider import LLMProvider
from utils.misc.msic import load_prompt

from langgraph.runtime import Runtime
from ai.agents.base_agent import BaseContext

logger = LogHelper.get_logger(__name__)

def polisher(state: PolishWorkerState, runtime: Runtime[BaseContext]) -> Command:
    """
    润色段落
    Args:
        state: PolishWorkerState 润色任务状态
    Returns:
        Command:
    """
    logger.info("polisher开始", extra=runtime.context.model_dump())
    segment = state.segment
    id = segment.id
    text = segment.text

    # 润色段落
    llm = LLMProvider.get_llm(TRANSCRIBE_POLISH_LLM_GROUP)
    prompt = load_prompt(TRANSCRIBE_POLISH_PROMPT_PATH, input=text)
    result = llm.invoke(
        prompt
    )

    polished_transcript = result.content.strip()
    logger.info("polisher结束", extra=runtime.context.model_dump())
    return Command(
        update={
            "after_segments": [Segment(id=id, text=polished_transcript)]
        }
    )
