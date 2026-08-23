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
class TencentDynamicPdfConverter(BasePdfConverter):
    def __init__(self, **kwargs):
        """
        kwargs: secret_id, secret_key, token, region
        """
        super().__init__(**kwargs)
        self.secret_id = kwargs.get("secret_id")
        self.secret_key = kwargs.get("secret_key")
        self.token = kwargs.get("token", None)
        self.region = kwargs.get("region")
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


kwargs_converter_dict: dict[dict[str, Any], TencentDynamicPdfConverter] = dict()


class TencentDynamicPdfConverterBuilder(BasePdfConverterBuilder):
    @override
    def name(self) -> str:
        return "tencent-dynamic"

    @override
    def create(self, **kwargs) -> BasePdfConverter:
        """
        kwargs: secret_id, secret_key, token, region
        """
        if kwargs not in kwargs_converter_dict:
            kwargs_converter_dict[kwargs] = TencentDynamicPdfConverter(**kwargs)
        return kwargs_converter_dict[kwargs]
