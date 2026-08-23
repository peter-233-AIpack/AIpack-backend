from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field

from utils.misc.const import EMPTY_STR


class AsrStatus:
    WAITING = 0
    DOING = 1
    RESULT_READY = 2
    SUCCESS = 3
    FAILED = 4


class AsrResult(BaseModel):
    status: int = Field(default=AsrStatus.WAITING, description="任务执行状态")
    text: str = Field(default=EMPTY_STR, description="ASR文本结果")
    data: Any = Field(default=None, description="额外信息")


class BaseAsrHelper(ABC):

    def __init__(self, **kwargs):
        pass

    @abstractmethod
    def start_task(self, data: bytes = ..., data_url: str = ..., **kwargs) -> str:
        """
        启动语音识别任务

        Args:
            data: 语音数据，原始文件字节
            data_url: 语音数据的url，当data为空时，必须提供data_url
            **kwargs: 其他参数
        Returns:
            str: 任务id
        """
        pass

    @abstractmethod
    def get_task_result(self, taskid: str) -> AsrResult:
        """
        获取语音识别任务结果

        Args:
            taskid: 语音识别任务id

        Returns:
            AsrResult: 语音识别结果
        """
        pass


class BaseAsrHelperBuilder(ABC):
    @abstractmethod
    def name(self) -> str:
        """
        获取语音识别助手的名称
        """
        pass

    @abstractmethod
    def create(self, **kwargs) -> BaseAsrHelper:
        """
        创建语音识别助手实例

        Args:
            kwargs: 语音识别助手的参数

        """
        pass
