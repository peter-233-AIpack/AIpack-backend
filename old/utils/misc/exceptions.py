import logging
from enum import Enum
from typing import Any

from pydantic import BaseModel


class StatusElem(BaseModel):
    code: int
    message: str
    log_level: int = logging.ERROR
    include_traceback: bool = True


class StatusCode(Enum):
    SUCCESS = StatusElem(code=200, message="Operation successful", log_level=logging.INFO, include_traceback=False)

    INTERNAL_ERROR = StatusElem(code=500, message="Internal server error")
    BAD_REQUEST = StatusElem(code=400, message="Bad request", log_level=logging.ERROR)
    FAILURE = StatusElem(code=404, message="Resource not found", log_level=logging.ERROR)

    EMAIL_ALREADY_REGISTERED = StatusElem(code=421, message="Email already registered", log_level=logging.INFO, include_traceback=False)
    EMAIL_NOT_REGISTERED = StatusElem(code=422, message="Email not registered", log_level=logging.INFO, include_traceback=False)

    PASSWORD_INCORRECT = StatusElem(code=423, message="Password incorrect", log_level=logging.INFO, include_traceback=False)
    INVALID_FILENAME = StatusElem(code=424, message="Invalid filename", log_level=logging.INFO, include_traceback=False)
    FILE_NOT_FOUND = StatusElem(code=425, message="File not found", log_level=logging.INFO, include_traceback=False)
    ACCESS_DENIED = StatusElem(code=426, message="Access denied", log_level=logging.INFO, include_traceback=False)
    INVALID_SIGNATURE = StatusElem(code=427, message="Invalid signature", log_level=logging.INFO, include_traceback=False)
    INVALID_TOKEN = StatusElem(code=428, message="Invalid token", log_level=logging.INFO, include_traceback=False)
    FILE_SIZE_EXCEEDED = StatusElem(code=429, message="File size exceeded, currently supports below 5GB per file",
                                    log_level=logging.INFO, include_traceback=False)

    HELPER_NOT_FOUND = StatusElem(code=531, message="Helper not found")
    PARAMS_INVALID = StatusElem(code=532, message="Parameters invalid", log_level=logging.ERROR)
    CLOUD_SERVICE_FAILED = StatusElem(code=533, message="Cloud service failed", log_level=logging.ERROR)
    AGENT_NOT_INITIALIZED = StatusElem(code=534, message="Agent not initialized", log_level=logging.ERROR)
    INDEX_NOT_VALID = StatusElem(code=535, message="Index not valid", log_level=logging.ERROR)
    BUCKET_NOT_FOUND = StatusElem(code=536, message="Bucket not found", log_level=logging.ERROR)

class AIPackException(Exception):
    status_code: StatusCode
    code: int
    message: str
    data: Any

    def __init__(self, status_code: StatusCode, message: str | None = None, data: Any = None):
        self.status_code = status_code
        self.code = status_code.value.code
        self.message = message if message is not None else status_code.value.message
        self.data = data
        super().__init__(self.message)


def resolve_status_log_level(status_code: StatusCode) -> int:
    return status_code.value.log_level


def should_include_traceback(status_code: StatusCode) -> bool:
    return status_code.value.include_traceback
