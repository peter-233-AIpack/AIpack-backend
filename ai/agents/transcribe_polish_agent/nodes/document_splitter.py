from typing import TypedDict, List, Annotated

from langgraph.types import Send, Command

from ai.agents.transcribe_polish_agent.const import DOCUMENT_SPLITTER_LLM_GROUP
from ai.agents.transcribe_polish_agent.states.transcribe_polish_state import TranscribePolishState, Paragraph
from utils.helpers.local_storage_helper import LocalStorageHelper
from utils.utils import load_prompt, get_llm, return_llm
from loguru import logger


class OutputFormat(TypedDict):
    """
    转录分割器输出格式
    """
    paragraphs: Annotated[List[Paragraph], ..., "分割后的记录段落列表"]


def document_splitter(state: TranscribePolishState) -> Command:
    requestid = state["_global_request_id"]
    local_helper = LocalStorageHelper()

    local_helper.log(requestid, "document splitter start.")

    raw_transcribe_text = state["raw_transcribe_text"]

    # polish the transcript
    local_helper.log(requestid, "document splitter wait for llm.")
    llm = get_llm(DOCUMENT_SPLITTER_LLM_GROUP)
    local_helper.log(requestid, "document splitter successfully get llm.")
    llm = llm.with_structured_output(OutputFormat, include_raw=True)

    prompt = load_prompt("document_splitter.md", input=raw_transcribe_text)
    result = llm.invoke(
        prompt
    )
    return_llm(DOCUMENT_SPLITTER_LLM_GROUP)
    local_helper.log(requestid, "document splitter successfully return llm.")

    paragraphs = result['parsed']['paragraphs']
    local_helper.log(requestid, f"document splitter, paragraphs count: {len(paragraphs)}")

    local_helper.log(requestid, "document_splitter end.")

    return Command(
        update={
            "raw_paragraphs": paragraphs
        }
    )
