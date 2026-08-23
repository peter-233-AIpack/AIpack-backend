import base64
import json
from typing import override, Any

from tencentcloud.asr.v20190614.asr_client import AsrClient
from tencentcloud.asr.v20190614.models import CreateRecTaskRequest, DescribeTaskStatusRequest
from tencentcloud.common.credential import Credential

from utils.asr.base_asr_helper import BaseAsrHelper, BaseAsrHelperBuilder, AsrResult, AsrStatus
from utils.misc.const import MB
from utils.misc.exceptions import AIPackException, StatusCode


class TencentDynamicAsrHelper(BaseAsrHelper):
    """
    腾讯云语音识别助手
    https://cloud.tencent.com/document/product/1093/37823
    """

    def __init__(self, **kwargs):
        """
        kwargs:
            secret_id: str
            secret_key: str
            token: str
            region: str
        """
        super().__init__(**kwargs)
        self.secret_id = kwargs.get("secret_id")
        self.secret_key = kwargs.get("secret_key")
        self.token = kwargs.get("token", None)
        self.region = kwargs.get("region")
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


kwargs_helper_dict: dict[str, TencentDynamicAsrHelper] = dict()


class TencentDynamicAsrHelperBuilder(BaseAsrHelperBuilder):
    @override
    def name(self) -> str:
        return "tencent-dynamic"

    @override
    def create(self, **kwargs) -> BaseAsrHelper:
        config_key = json.dumps(kwargs)
        if config_key not in kwargs_helper_dict:
            kwargs_helper_dict[config_key] = TencentDynamicAsrHelper(**kwargs)
        return kwargs_helper_dict[config_key]
