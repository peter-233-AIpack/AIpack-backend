from langgraph.types import Send
from ai.agents.asr_agent.const import POLISHER
from ai.agents.asr_agent.state.asr_state import ASROverallState, PolishWorkerState


def assign_polish_workers(state: ASROverallState) -> list[Send]:
    """
    分配润色任务给每个段落
    Args:
        state: ASRState

    Returns:
        list[Send]: 每个段落的润色任务
    """
    return [
        Send(POLISHER, PolishWorkerState(
            segment=s
        )) for s in state.before_segments
    ]
