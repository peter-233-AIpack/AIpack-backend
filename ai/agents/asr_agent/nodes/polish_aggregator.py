import logging
from langgraph.runtime import Runtime
from langgraph.types import Command
from ai.agents.asr_agent.state.asr_state import ASROverallState
from ai.agents.base_agent import BaseContext
from utils.log.setup import LogHelper

logger = LogHelper.get_logger(__name__)


def polish_aggregator(state: ASROverallState, runtime: Runtime[BaseContext]) -> Command:
    logger.info("polish_aggregator开始", extra=runtime.context.model_dump())
    after_segments = state.after_segments

    after_segments.sort(key=lambda x: x.id)
    final_transcript = '\n'.join([x.text for x in after_segments])
    logger.info("polish_aggregator结束", extra=runtime.context.model_dump())
    return Command(
        update={
            "final_transcript": final_transcript
        }
    )
