import base64
from typing import override, Any

from tencentcloud.asr.v20190614.asr_client import AsrClient
from tencentcloud.asr.v20190614.models import CreateRecTaskRequest, DescribeTaskStatusRequest
from tencentcloud.common.credential import Credential

from utils.asr.base_asr_helper import BaseAsrHelper, BaseAsrHelperBuilder, AsrResult, AsrStatus
from utils.misc.const import MB
from utils.misc.exceptions import AIPackException, StatusCode
from utils.misc.settings import settings

secret_id = settings.tencent_cloud.secret_id
secret_key = settings.tencent_cloud.secret_key
region = "ap-beijing"


class TencentAsrHelper(BaseAsrHelper):
    """
    腾讯云语音识别助手
    https://cloud.tencent.com/document/product/1093/37823
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.secret_id = secret_id
        self.secret_key = secret_key
        self.token = None
        self.region = region
        self.credential = Credential(self.secret_id, self.secret_key, self.token)
        self.client = AsrClient(self.credential, self.region)

    @override
    def start_task(self, *, data: bytes = ..., data_url: str = ..., **kwargs) -> str:
        req = CreateRecTaskRequest()
        req.EngineModelType = "16k_zh"
        req.ChannelNum = 1
        req.ResTextFormat = 0

        if data is not ...:
            # 需要小于等于5MB
            if len(data) > 5 * MB:
                raise AIPackException(StatusCode.PARAMS_INVALID, message="data 大小不能超过5MB")
            b64_data = base64.b64encode(data).decode('utf8')
            req.SourceType = 1
            req.Data = b64_data
        elif data_url is not ...:
            req.SourceType = 0
            req.Url = data_url
        else:
            raise AIPackException(StatusCode.PARAMS_INVALID, message="至少要提供data和data_url中的一个")

        resp = self.client.CreateRecTask(req)
        taskid = resp.Data.TaskId

        return str(taskid)

    @override
    def get_task_result(self, taskid: str) -> AsrResult:
        req = DescribeTaskStatusRequest()
        req.TaskId = int(taskid)
        resp = self.client.DescribeTaskStatus(req)

        tencent_status = resp.Data.Status
        tencent_status_convert_dict = {
            3: AsrStatus.FAILED,
            2: AsrStatus.SUCCESS,
            0: AsrStatus.WAITING,
            1: AsrStatus.DOING,
        }

        final_res = AsrResult(
            status=tencent_status_convert_dict[tencent_status],
            text=resp.Data.Result,
            data=resp,
        )

        return final_res


helper = TencentAsrHelper()


class TencentAsrHelperBuilder(BaseAsrHelperBuilder):
    @override
    def name(self) -> str:
        return "tencent"

    @override
    def create(self, **kwargs) -> BaseAsrHelper:
        return helper
