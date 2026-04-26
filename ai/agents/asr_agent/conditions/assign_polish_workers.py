import logging

from langgraph.runtime import Runtime
from langgraph.types import Send
from ai.agents.asr_agent.const import POLISHER
from ai.agents.asr_agent.state.asr_state import ASROverallState, PolishWorkerState
from ai.agents.base_agent import BaseContext
from utils.log.setup import LogHelper

logger = LogHelper.get_logger(__name__)


def assign_polish_workers(state: ASROverallState, runtime: Runtime[BaseContext]) -> list[Send]:
    """
    分配润色任务给每个段落
    Args:
        state: ASRState
        runtime: Runtime[BaseContext]

    Returns:
        list[Send]: 每个段落的润色任务
    """
    logger.info(f"分配润色任务给每个段落，段落数：{len(state.before_segments)}",
                extra=runtime.context.model_dump(),
                )

    return [
        Send(POLISHER, PolishWorkerState(
            segment=s
        )) for s in state.before_segments
    ]
