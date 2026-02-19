from langgraph.types import Command

from ai.agents.transcribe_polish_agent.states.transcribe_polish_state import TranscribePolishState
from loguru import logger

from utils.helpers.local_storage_helper import LocalStorageHelper


def transcribe_polished_aggregator(state: TranscribePolishState) -> Command:
    requestid = state["_global_request_id"]
    local_helper = LocalStorageHelper()
    local_helper.log(requestid, "transcribe polished aggregator start.")
    polished_paragraphs = state["polished_paragraphs"]

    polished_paragraphs_list = list(polished_paragraphs)
    polished_paragraphs_list.sort(key=lambda x: x['id'])

    polished_transcribe_text_no_newline = [(t['text'][:-1] if t['text'].endswith('\n') else t['text']) for t in polished_paragraphs_list]
    final_polish_transcribe_text = '\n'.join(polished_transcribe_text_no_newline)

    local_helper.log(requestid, "transcribe polished aggregator end.")

    return Command(
        update={
            "final_polish_transcribe_text": final_polish_transcribe_text
        }
    )
