import hashlib
from typing import override

from utils.misc.exceptions import AIPackException, StatusCode
from utils.pdf_converter.base_pdf_converter import (
    BasePdfConverter,
    BasePdfConverterBuilder,
    PDFConvertResult,
    PDFConvertStatus,
)


class TestModePdfConverter(BasePdfConverter):
    @override
    def start_task(self, data: bytes = ..., data_url: str = ..., **kwargs) -> str:
        if data is not ...:
            payload = data
        elif data_url is not ...:
            payload = data_url.encode("utf-8")
        else:
            raise AIPackException(StatusCode.PARAMS_INVALID, message="至少要提供data和data_url中的一个")

        h = hashlib.sha256(payload).hexdigest()[:16]
        return f"test-mode-pdf-task-{h}"

    @override
    def get_task_result(self, taskid: str) -> PDFConvertResult:
        # 不触网，直接返回确定性结果
        return PDFConvertResult(
            status=PDFConvertStatus.SUCCESS,
            url=f"test-mode://pdf-convert/{taskid}",
            data={
                "taskid": taskid,
                "text": "test-mode pdf converter output",
                "pages": 1,
            },
        )


converter = TestModePdfConverter()


class TestModePdfConverterBuilder(BasePdfConverterBuilder):
    @override
    def name(self) -> str:
        return "test-mode"

    @override
    def create(self, **kwargs) -> BasePdfConverter:
        return converter

