import logging
import time
from langgraph.runtime import Runtime
from langgraph.types import Command
from ai.agents.asr_agent.const import TRANSCRIPT_RAW_FILENAME, POLLING_QUERY_INTERVAL_SEC, URL_EXPIRE_SEC, \
    DB_STORAGE_HELPER_TYPE, ASR_HELPER_TYPE, COS_STORAGE_HELPER_TYPE
from ai.agents.asr_agent.state.asr_state import ASROverallState
from ai.agents.base_agent import BaseContext
from utils.asr.asr_helper_provider import AsrHelperProvider
from utils.asr.base_asr_helper import AsrStatus
from utils.cos_storage.base_cos_storage_helper import CosStorageType
from utils.cos_storage.cos_storage_helper_provider import CosStorageHelperProvider
from utils.db_storage.db_storage_helper_provider import DbStorageHelperProvider
from utils.log.setup import LogHelper
from utils.misc.const import HTTP_METHOD_GET
from utils.misc.exceptions import AIPackException, StatusCode

logger = LogHelper.get_logger(__name__)

def transcribe(state: ASROverallState, runtime: Runtime[BaseContext]) -> Command:
    """
    语音识别节点，将原始语音转换为文本。
    """
    logger.info("transcribe开始", extra=runtime.context.model_dump())

    request_id = runtime.context.request_id
    user_id = runtime.context.user_id
    ai_name = runtime.context.ai_name

    db_helper = DbStorageHelperProvider.get_helper(DB_STORAGE_HELPER_TYPE)
    cos_helper = CosStorageHelperProvider.get_helper(COS_STORAGE_HELPER_TYPE)

    # 获取音频/视频文件presigned_url
    record_cos_id = state.record_cos_id
    db_file = db_helper.get_file_by_id(record_cos_id)
    if not db_file:
        raise AIPackException(StatusCode.FILE_NOT_FOUND, message=f"COS 中未找到文件: id={record_cos_id}")
    if db_file.user_id != user_id:
        raise AIPackException(StatusCode.ACCESS_DENIED, message=f"用户{user_id} 在COS中没有文件: id={record_cos_id}")
    if db_file.is_public != 0:
        raise AIPackException(StatusCode.PARAMS_INVALID, message=f"文件{record_cos_id}的输入需要来自于 COS Private")
    record_presigned_url = cos_helper.get_presigned_url(
        CosStorageType.PRIVATE,
        user_id, ai_name, db_file.file_path, URL_EXPIRE_SEC, HTTP_METHOD_GET,
    )
    logger.info("获取到文件的presigned_url", extra=runtime.context.model_dump())

    # 初始化客户端并发送请求
    asr_helper = AsrHelperProvider.get_helper(ASR_HELPER_TYPE)
    logger.info("初始化ASR客户端", extra=runtime.context.model_dump())
    taskid = asr_helper.start_task(
        data_url=record_presigned_url,
    )
    while True:
        result = asr_helper.get_task_result(taskid)
        if result.status == AsrStatus.SUCCESS:
            break
        elif result.status == AsrStatus.FAILED:
            exec = AIPackException(StatusCode.CLOUD_SERVICE_FAILED, message=f"语音识别任务{taskid}失败")
            raise exec
        else:
            time.sleep(POLLING_QUERY_INTERVAL_SEC)

    # 中间结果，保存一份到COS中
    logger.info(f"语音识别任务{taskid}成功，准备保存原始文本到COS和DB", extra=runtime.context.model_dump())
    transcript = result.text
    result_cos_filename = TRANSCRIPT_RAW_FILENAME.format(request_id=request_id)
    binary_data = transcript.encode("utf-8")
    cos_helper.store(
        CosStorageType.ARCHIVE, user_id, ai_name, result_cos_filename, data=binary_data
    )
    logger.info(f"语音识别任务{taskid}成功，原始文本已保存到COS: {result_cos_filename}", extra=runtime.context.model_dump())
    db_helper.create_archive(
        user_id, ai_name, request_id, result_cos_filename, result_cos_filename
    )
    logger.info(f"语音识别任务{taskid}成功，原始文本已保存到DB: {request_id}", extra=runtime.context.model_dump())

    return Command(
        update={
            "taskid": taskid,
            "raw_transcript": transcript
        }
    )
