import base64
from typing import override, Any

from tencentcloud.common.credential import Credential
from tencentcloud.lkeap.v20240522 import models
from tencentcloud.lkeap.v20240522.lkeap_client import LkeapClient

from utils.misc.const import MB
from utils.misc.exceptions import AIPackException, StatusCode
from utils.pdf_converter.base_pdf_converter import BasePdfConverterBuilder, BasePdfConverter, PDFConvertResult, \
    PDFConvertStatus


# https://cloud.tencent.com/document/product/1772/115345
class TencentPdfConverter(BasePdfConverter):
    def __init__(self, *, secret_id: str, secret_key: str, region: str = "ap-guangzhou", token: str | None = None, **kwargs):
        """
        kwargs: secret_id, secret_key, token, region
        """
        super().__init__(**kwargs)
        self.secret_id = secret_id
        self.secret_key = secret_key
        self.token = token
        self.region = region
        self.credential = Credential(self.secret_id, self.secret_key, self.token)
        self.client = LkeapClient(self.credential, self.region)

    @override
    def start_task(self, data: bytes = ..., data_url: str = ..., **kwargs) -> str:
        req = models.CreateReconstructDocumentFlowRequest()
        req.FileType = "PDF"

        if data_url is not ...:
            req.FileUrl = data_url
        elif data is not ...:
            b64_data = base64.b64encode(data).decode("utf8")
            # base64后的数据不得超过8M
            if len(b64_data) > 8 * MB:
                raise AIPackException(StatusCode.PARAMS_INVALID, message="base64后的数据不得超过8M")
            req.FileBase64 = b64_data

        resp = self.client.CreateReconstructDocumentFlow(req)
        return resp.TaskId

    @override
    def get_task_result(self, taskid: str) -> PDFConvertResult:
        req = models.GetReconstructDocumentResultRequest()
        req.TaskId = taskid

        resp = self.client.GetReconstructDocumentResult(req)
        tencent_status = resp.Status
        tencent_status_dict = {
            "Success": PDFConvertStatus.SUCCESS,
            "Processing": PDFConvertStatus.DOING,
            "Pause": PDFConvertStatus.DOING,
            "Failed": PDFConvertStatus.FAILED,
            "WaitExecute": PDFConvertStatus.WAITING,
        }

        final_res = PDFConvertResult(
            status=tencent_status_dict[tencent_status],
            url=resp.DocumentRecognizeResultUrl,
            data=resp,
        )
        return final_res

class TencentPdfConverterBuilder(BasePdfConverterBuilder):
    @override
    def name(self) -> str:
        return "tencent"

    @override
    def create(self, **kwargs) -> BasePdfConverter:
        secret_id = kwargs["secret_id"]
        secret_key = kwargs["secret_key"]
        region = kwargs.get("region", "ap-guangzhou")
        token = kwargs.get("token")

        cache_key = (secret_id, secret_key, region, token)
        if not hasattr(self, "_cache"):
            self._cache = {}
        cache: dict[tuple[str, str, str, str | None], BasePdfConverter] = self._cache
        if cache_key not in cache:
            cache[cache_key] = TencentPdfConverter(
                secret_id=secret_id,
                secret_key=secret_key,
                region=region,
                token=token,
            )
        return cache[cache_key]
