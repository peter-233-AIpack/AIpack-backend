from enum import Enum

from pydantic import BaseModel
from typing import Any, TypeVar, Generic, Literal

T = TypeVar('T')


class StatusElem(BaseModel):
    code: int
    message: str


class StatusCode(Enum):
    SUCCESS = StatusElem(code=200, message="Operation successful")
    INTERNAL_ERROR = StatusElem(code=500, message="Internal server error")
    BAD_REQUEST = StatusElem(code=400, message="Bad request")
    FAILURE = StatusElem(code=404, message="Resource not found")

    EMAIL_ALREADY_REGISTERED = StatusElem(code=421, message="Email already registered")
    EMAIL_NOT_REGISTERED = StatusElem(code=422, message="Email not registered")
    PASSWORD_INCORRECT = StatusElem(code=423, message="Password incorrect")
    INVALID_FILENAME = StatusElem(code=424, message="Invalid filename")
    FILE_NOT_FOUND = StatusElem(code=425, message="File not found")
    ACCESS_DENIED = StatusElem(code=426, message="Access denied")
    INVALID_SIGNATURE = StatusElem(code=427, message="Invalid signature")
    INVALID_TOKEN = StatusElem(code=428, message="Invalid token")
    FILE_SIZE_EXCEEDED = StatusElem(code=429, message="File size exceeded, currently supports below 5GB per file")


class ResponseVo(BaseModel, Generic[T]):
    code: int
    type: Literal["success", "error", "warning", "info", "none"]
    message: str
    data: T

    @staticmethod
    def success(data: T, message: str = StatusCode.SUCCESS.value.message) -> "ResponseVo[T]":
        code = StatusCode.SUCCESS.value.code
        msg = message
        return ResponseVo(code=code, type="success", message=msg, data=data)

    @staticmethod
    def error(data: T, message: str = StatusCode.FAILURE.value.message) -> "ResponseVo[T]":
        code = StatusCode.FAILURE.value.code
        msg = message
        return ResponseVo(code=code, type="error", message=msg, data=data)

    @staticmethod
    def silent_success(data: T) -> "ResponseVo[T]":
        code = StatusCode.SUCCESS.value.code
        msg = StatusCode.SUCCESS.value.message
        return ResponseVo(code=code, type="none", message=msg, data=data)

    @staticmethod
    def silent_failed(data: T) -> "ResponseVo[T]":
        code = StatusCode.FAILURE.value.code
        msg = StatusCode.FAILURE.value.message
        return ResponseVo(code=code, type="none", message=msg, data=data)

    @staticmethod
    def build(status_code: StatusCode, rtype: Literal["success", "error", "warning", "info", "none"], data: T,
              message: str = None) -> "ResponseVo[T]":
        code = status_code.value.code
        msg = message if message else status_code.value.message
        return ResponseVo(code=code, type=rtype, message=msg, data=data)


class AIPackException(Exception):
    status_code: StatusCode

    def __init__(self, status_code: StatusCode):
        self.status_code = status_code
        super().__init__(self.status_code.value.message)
