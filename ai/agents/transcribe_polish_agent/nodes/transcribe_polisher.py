from langgraph.types import Command

from ai.agents.transcribe_polish_agent.const import TRANSCRIBE_POLISHER_LLM_GROUP
from ai.agents.transcribe_polish_agent.states.transcribe_polish_state import RawParagraphState, Paragraph
from utils.helpers.local_storage_helper import LocalStorageHelper
from utils.utils import load_prompt, get_llm, return_llm
from loguru import logger


def transcribe_polisher(state: RawParagraphState):
    requestid = state["_global_request_id"]
    local_helper = LocalStorageHelper()
    local_helper.log(requestid, "transcribe_polisher start.")

    id = state["paragraph"]["id"]
    summary = state["paragraph"]["summary"]
    text = state["paragraph"]["text"]

    # polish the transcript
    local_helper.log(requestid, "transcribe_polisher wait for llm.")
    llm = get_llm(TRANSCRIBE_POLISHER_LLM_GROUP)
    local_helper.log(requestid, "transcribe_polisher successfully get llm.")

    prompt = load_prompt("transcribe_polish.md", input=text)
    result = llm.invoke(
        prompt
    )
    return_llm(TRANSCRIBE_POLISHER_LLM_GROUP)
    local_helper.log(requestid, "transcribe_polisher successfully return llm.")

    polished_transcript = result.content.strip()

    local_helper.log(requestid, "transcribe_polisher end.")

    return Command(
        update={
            "polished_paragraphs": [Paragraph(id=id, summary=summary, text=polished_transcript)]
        }
    )

