import logging
from dataclasses import dataclass
from enum import Enum
from typing import Any


@dataclass(frozen=True, slots=True)
class StatusElem:
    code: int
    message: str
    log_level: int = logging.ERROR
    include_traceback: bool = True


class StatusCode(Enum):
    SUCCESS = StatusElem(code=200, message="Operation successful", log_level=logging.INFO, include_traceback=False)

    BAD_REQUEST = StatusElem(code=400, message="Bad request", log_level=logging.WARNING, include_traceback=False)
    FAILURE = StatusElem(code=404, message="Resource not found", log_level=logging.WARNING, include_traceback=False)
    INTERNAL_ERROR = StatusElem(code=500, message="Internal server error", log_level=logging.ERROR, include_traceback=True)

    # Auth & user errors (421-428)
    EMAIL_ALREADY_REGISTERED = StatusElem(code=421, message="Email already registered", log_level=logging.INFO, include_traceback=False)
    EMAIL_NOT_REGISTERED = StatusElem(code=422, message="Email not registered", log_level=logging.INFO, include_traceback=False)
    PASSWORD_INCORRECT = StatusElem(code=423, message="Password incorrect", log_level=logging.INFO, include_traceback=False)
    INVALID_FILENAME = StatusElem(code=424, message="Invalid filename", log_level=logging.INFO, include_traceback=False)
    FILE_NOT_FOUND = StatusElem(code=425, message="File not found", log_level=logging.INFO, include_traceback=False)
    ACCESS_DENIED = StatusElem(code=426, message="Access denied", log_level=logging.INFO, include_traceback=False)
    INVALID_SIGNATURE = StatusElem(code=427, message="Invalid signature", log_level=logging.WARNING, include_traceback=False)
    INVALID_TOKEN = StatusElem(code=428, message="Invalid token", log_level=logging.INFO, include_traceback=False)
    FILE_SIZE_EXCEEDED = StatusElem(
        code=429,
        message="File size exceeded limit",
        log_level=logging.INFO,
        include_traceback=False,
    )

    # Upload session errors (430-433)
    UPLOAD_NOT_FOUND = StatusElem(code=430, message="Upload session not found", log_level=logging.INFO, include_traceback=False)
    UPLOAD_EXPIRED = StatusElem(code=431, message="Upload session expired", log_level=logging.INFO, include_traceback=False)
    UPLOAD_INVALID_STATE = StatusElem(code=432, message="Upload session is not in uploading state", log_level=logging.INFO, include_traceback=False)
    INVALID_PART_LIST = StatusElem(code=433, message="Invalid multipart upload part list", log_level=logging.INFO, include_traceback=False)

    # Server / infrastructure errors (532-536)
    PARAMS_INVALID = StatusElem(code=532, message="Parameters invalid", log_level=logging.ERROR, include_traceback=True)
    STORAGE_SERVICE_FAILED = StatusElem(code=533, message="Object storage service failed", log_level=logging.ERROR, include_traceback=True)
    BUCKET_NOT_FOUND = StatusElem(code=536, message="Bucket not found", log_level=logging.ERROR, include_traceback=True)


class AIPackException(Exception):
    def __init__(self, status_code: StatusCode, message: str | None = None, data: Any = None) -> None:
        self.status_code = status_code
        self.code = status_code.value.code
        self.message = message if message is not None else status_code.value.message
        self.data = data
        super().__init__(self.message)


def resolve_status_log_level(status_code: StatusCode) -> int:
    return status_code.value.log_level


def should_include_traceback(status_code: StatusCode) -> bool:
    return status_code.value.include_traceback
