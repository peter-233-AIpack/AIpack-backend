from langgraph.types import Command

from ai.agents.asr_agent.state.asr_state import ASROverallState


def polish_aggregator(state: ASROverallState) -> Command:
    after_segments = state.after_segments

    after_segments.sort(key=lambda x: x.id)
    final_transcript = '\n'.join([x.text for x in after_segments])

    return Command(
        update={
            "final_transcript": final_transcript
        }
    )
