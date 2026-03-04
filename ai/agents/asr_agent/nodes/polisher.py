from langgraph.types import Command

from ai.agents.asr_agent.const import TRANSCRIBE_POLISH_LLM_GROUP, TRANSCRIBE_POLISH_PROMPT_PATH
from ai.agents.asr_agent.state.asr_state import PolishWorkerState, Segment
from utils.utils import get_llm, load_prompt, return_llm


def polisher(state: PolishWorkerState) -> Command:
    """
    润色段落
    Args:
        state: PolishWorkerState 润色任务状态
    Returns:
        Command:
    """

    segment = state.segment
    id = segment.id
    text = segment.text

    # 润色段落
    llm = get_llm(TRANSCRIBE_POLISH_LLM_GROUP)
    prompt = load_prompt(TRANSCRIBE_POLISH_PROMPT_PATH, input=text)
    result = llm.invoke(
        prompt
    )
    return_llm(TRANSCRIBE_POLISH_LLM_GROUP)

    polished_transcript = result.content.strip()

    return Command(
        update={
            "after_segments": [Segment(id=id, text=polished_transcript)]
        }
    )