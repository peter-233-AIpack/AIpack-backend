from typing import Any, Literal

from pydantic import BaseModel

from app.core.exceptions import AIPackException, StatusCode

ResponseType = Literal["success", "error", "warning", "info", "none"]


class ResponseVo[T](BaseModel):
    code: int
    type: ResponseType
    message: str
    data: T | None = None

    @staticmethod
    def success(data: T | None = None, message: str = StatusCode.SUCCESS.value.message) -> "ResponseVo[T]":
        return ResponseVo(code=StatusCode.SUCCESS.value.code, type="success", message=message, data=data)

    @staticmethod
    def silent_success(data: T | None = None) -> "ResponseVo[T]":
        return ResponseVo(
            code=StatusCode.SUCCESS.value.code,
            type="none",
            message=StatusCode.SUCCESS.value.message,
            data=data,
        )

    @staticmethod
    def error(data: T | None = None, message: str = StatusCode.FAILURE.value.message) -> "ResponseVo[T]":
        return ResponseVo(code=StatusCode.FAILURE.value.code, type="error", message=message, data=data)

    @staticmethod
    def build(
        status_code: StatusCode,
        rtype: ResponseType,
        data: T | None = None,
        message: str | None = None,
    ) -> "ResponseVo[T]":
        msg = message if message is not None else status_code.value.message
        return ResponseVo(code=status_code.value.code, type=rtype, message=msg, data=data)

    @staticmethod
    def from_exception(exc: AIPackException, rtype: ResponseType = "none") -> "ResponseVo[Any]":
        return ResponseVo(code=exc.code, type=rtype, message=exc.message, data=exc.data)


class PageData[T](BaseModel):
    items: list[T]
    total: int
    offset: int
    limit: int
