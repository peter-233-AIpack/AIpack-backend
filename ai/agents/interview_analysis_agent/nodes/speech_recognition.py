import time
from enum import Enum

from langgraph.types import Command
from tencentcloud.asr.v20190614.asr_client import AsrClient
from tencentcloud.asr.v20190614.models import CreateRecTaskRequest, DescribeTaskStatusResponse, \
    DescribeTaskStatusRequest
from tencentcloud.common import credential

from ai.agents.interview_analysis_agent.const import URL_EXPIRE_SEC, POLLING_QUERY_INTERVAL_SEC, TRANSCRIPT_RAW_FILENAME
from ai.agents.interview_analysis_agent.states.interview_analysis_state import InterviewAnalysisState
from utils.const import HTTP_METHOD_GET
from utils.helpers.cos_storage_helper import CosStorageHelper, TencentCloudRegion, CosStorageType
from utils.helpers.db_storage_helper import DBStorageHelper
from utils.helpers.local_storage_helper import LocalStorageHelper
from utils.utils import settings

# 加载配置文件
TEMP_ROOT = settings.tmp_root


class TencentAsrStatus(Enum):
    WAITING = 0
    DOING = 1
    SUCCESS = 2
    FAILED = 3


def speech_recognition(state: InterviewAnalysisState) -> Command:
    """
    语音识别节点，将原始语音转换为文本。
    """

    requestid = state['_global_request_id']
    userid = state['_global_user_id']
    ainame = state['_global_ai_name']

    local_helper = LocalStorageHelper()
    db_helper = DBStorageHelper()
    cos_helper = CosStorageHelper(TencentCloudRegion.AP_BEIJING)

    local_helper.log(requestid, f"speech_recognition start.")

    # 获取音频/视频文件presigned_url
    record_cos_id = state["record_cos_id"]
    db_file = db_helper.get_file_by_id(record_cos_id)
    if not db_file:
        raise FileNotFoundError(f"COS 中未找到文件: id={record_cos_id}")
    if db_file.user_id != state['_global_user_id']:
        raise PermissionError(f"用户{state['_global_user_id']} 在COS中没有文件: id={record_cos_id}")
    if db_file.is_public != 0:
        raise PermissionError(f"文件{record_cos_id}的输入需要来自于 COS Private")
    record_presigned_url = cos_helper.get_presigned_url(
        CosStorageType.PRIVATE, userid, ainame, db_file.file_path, HTTP_METHOD_GET, URL_EXPIRE_SEC
    )
    local_helper.log(requestid, f"successfully locate the presigned url")

    # 提交语音识别任务
    secret_id = settings.tencent_cloud.secret_id
    secret_key = settings.tencent_cloud.secret_key

    # 初始化客户端并发送请求
    cred = credential.Credential(secret_id, secret_key)
    asr_client = AsrClient(cred, TencentCloudRegion.AP_BEIJING)

    ## https://cloud.tencent.com/document/product/1093/37823#SDK
    req1 = CreateRecTaskRequest()
    req1.EngineModelType = "16k_zh"
    req1.ChannelNum = 1
    req1.ResTextFormat = 0
    req1.SourceType = 0
    req1.Url = record_presigned_url

    resp1 = asr_client.CreateRecTask(req1)
    taskid = resp1.Data.TaskId
    local_helper.log(requestid, f"successfully create the asr task, taskid={taskid}")

    # 轮询查询结果，这个的间隔时间需要长一些
    req2 = DescribeTaskStatusRequest()
    req2.TaskId = taskid
    terminated_status = (TencentAsrStatus.SUCCESS.value, TencentAsrStatus.FAILED.value)
    while True:
        resp2 = asr_client.DescribeTaskStatus(req2)
        if resp2.Data.Status in terminated_status:
            break
        time.sleep(POLLING_QUERY_INTERVAL_SEC)
    if resp2.Data.Status != TencentAsrStatus.SUCCESS.value:
        raise ValueError(f"NODE {speech_recognition.__name__} 语音识别任务失败: resp={resp2}")

    local_helper.log(requestid, f"successfully get the asr task status, status={resp2.Data.Status}")

    # 中间结果，保存一份到COS中
    transcript = resp2.Data.Result
    result_cos_filename = TRANSCRIPT_RAW_FILENAME.format(requestid)
    binary_data = transcript.encode("utf-8")
    cos_helper.store(
        CosStorageType.ARCHIVE, userid, ainame, result_cos_filename, data=binary_data
    )
    db_helper.create_archive(
        userid, ainame, requestid, result_cos_filename, result_cos_filename
    )
    local_helper.log(requestid, f"successfully store the raw transcript to cos, filename={result_cos_filename}")

    return Command(
        update={
            "taskid": taskid,
            "raw_transcript": transcript
        }
    )
