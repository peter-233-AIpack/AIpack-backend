import base64
from typing import override, Any

from tencentcloud.asr.v20190614.asr_client import AsrClient
from tencentcloud.asr.v20190614.models import CreateRecTaskRequest, DescribeTaskStatusRequest
from tencentcloud.common.credential import Credential

from utils.asr.base_asr_helper import BaseAsrHelper, BaseAsrHelperBuilder, AsrResult, AsrStatus
from utils.misc.const import MB
from utils.misc.exceptions import AIPackException, StatusCode


class TencentAsrHelper(BaseAsrHelper):
    """
    腾讯云语音识别助手
    https://cloud.tencent.com/document/product/1093/37823
    """

    def __init__(self, *, secret_id: str, secret_key: str, region: str = "ap-beijing", engine_model_type: str = "16k_zh", **kwargs):
        super().__init__(**kwargs)
        self.secret_id = secret_id
        self.secret_key = secret_key
        self.token = None
        self.region = region
        self.engine_model_type = engine_model_type
        self.credential = Credential(self.secret_id, self.secret_key, self.token)
        self.client = AsrClient(self.credential, self.region)

    @override
    def start_task(self, *, data: bytes = ..., data_url: str = ..., **kwargs) -> str:
        req = CreateRecTaskRequest()
        req.EngineModelType = self.engine_model_type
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

class TencentAsrHelperBuilder(BaseAsrHelperBuilder):
    @override
    def name(self) -> str:
        return "tencent"

    @override
    def create(self, **kwargs) -> BaseAsrHelper:
        secret_id = kwargs["secret_id"]
        secret_key = kwargs["secret_key"]
        region = kwargs.get("region", "ap-beijing")
        engine_model_type = kwargs.get("engine_model_type", "16k_zh")

        cache_key = (secret_id, secret_key, region, engine_model_type)
        if not hasattr(self, "_cache"):
            self._cache = {}
        cache: dict[tuple[str, str, str, str], BaseAsrHelper] = self._cache
        if cache_key not in cache:
            cache[cache_key] = TencentAsrHelper(
                secret_id=secret_id,
                secret_key=secret_key,
                region=region,
                engine_model_type=engine_model_type,
            )
        return cache[cache_key]
