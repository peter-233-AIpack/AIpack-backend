from langchain_core.runnables import RunnableConfig
from langgraph.types import Command
from loguru import logger

from ai.agents.interview_analysis_agent.const import TRANSCRIPT_POLISHED_FILENAME
from ai.agents.interview_analysis_agent.states.interview_analysis_state import InterviewAnalysisState
from ai.agents.transcribe_polish_agent.states.transcribe_polish_state import TranscribePolishState
from ai.agents.transcribe_polish_agent.transcribe_polish_agent import TranscribePolishAgent
from utils.helpers.cos_storage_helper import CosStorageHelper, TencentCloudRegion, CosStorageType
from utils.helpers.db_storage_helper import DBStorageHelper
from utils.helpers.local_storage_helper import LocalStorageHelper

agent = TranscribePolishAgent()


def transcribe_polish_executor(state: InterviewAnalysisState, config: RunnableConfig) -> Command:
    sanitized_transcript = state['sanitized_transcript']

    requestid = state['_global_request_id']
    ainame = agent.name()
    userid = state['_global_user_id']
    local_helper = LocalStorageHelper()
    cos_helper = CosStorageHelper(TencentCloudRegion.AP_BEIJING)
    db_helper = DBStorageHelper()

    # 调用代理
    new_state = TranscribePolishState(
        _global_request_id=requestid,
        _global_ai_name=ainame,
        _global_user_id=userid,
        raw_transcribe_text=sanitized_transcript,
    )
    res, _ = agent.invoke(
        new_state,
        config,
    )

    # 保存润色结果到COS
    polished_transcript = res['final_polish_transcribe_text']
    cos_filename = TRANSCRIPT_POLISHED_FILENAME.format(requestid)
    cos_data = polished_transcript.encode("utf-8")
    cos_helper.store(
        CosStorageType.ARCHIVE,
        userid, ainame, cos_filename, data=cos_data
    )
    db_helper.create_archive(
        userid, ainame, requestid, cos_filename, cos_filename
    )
    local_helper.log(requestid, f"保存润色结果到COS，文件名：{cos_filename}")

    return Command(
        update={
            "polished_transcript": polished_transcript,
        }
    )
