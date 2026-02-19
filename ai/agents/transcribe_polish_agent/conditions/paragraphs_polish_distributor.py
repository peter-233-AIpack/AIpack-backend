from typing import List

from langgraph.types import Send
from loguru import logger

from ai.agents.transcribe_polish_agent.const import TRANSCRIBE_POLISHER
from ai.agents.transcribe_polish_agent.states.transcribe_polish_state import TranscribePolishState
from utils.helpers.local_storage_helper import LocalStorageHelper


def paragraphs_polish_distributor(state: TranscribePolishState) -> List[Send]:
    requestid = state["_global_request_id"]
    ainame = state["_global_ai_name"]
    userid = state["_global_user_id"]
    local_helper = LocalStorageHelper()

    local_helper.log(requestid, "paragraph polish distributor start.")

    raw_paragraphs = state["raw_paragraphs"]
    local_helper.log(requestid, f"paragraph polish distributor, raw_paragraphs count: {len(raw_paragraphs)}")

    local_helper.log(requestid, "paragraph polish distributor end.")
    return [Send(
        node=TRANSCRIBE_POLISHER,
        arg={
            "_global_request_id": requestid,
            "_global_user_id": userid,
            "_global_ai_name": ainame,
            "paragraph": paragraph
        }
    ) for paragraph in raw_paragraphs]
