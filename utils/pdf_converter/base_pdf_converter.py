from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field


class PDFConvertStatus:
    WAITING = 0
    DOING = 1
    RESULT_READY = 2
    SUCCESS = 3
    FAILED = 4


class PDFConvertResult(BaseModel):
    status: int = Field(default=PDFConvertStatus.WAITING, description="任务状态")
    url: str = Field(default="", description="结果文档的url")
    data: Any = Field(default=None, description="任务结果数据")


class BasePdfConverter(ABC):
    def __init__(self, **kwargs):
        pass

    @abstractmethod
    def start_task(self, data: bytes = ..., data_url: str = ..., **kwargs) -> str:
        """
        启动文档解析任务

        Args:
            data: pdf字节数据
            data_url: pdf文档url
            **kwargs: 其他参数

        Returns:
            str: 任务标识符

        """
        pass

    @abstractmethod
    def get_task_result(self, taskid: str) -> PDFConvertResult:
        """
        获取文档解析任务结果

        Args:
            taskid: 任务标识符

        Returns:
            PDFConvertResult: 任务结果
        """
        pass


class BasePdfConverterBuilder(ABC):
    @abstractmethod
    def name(self) -> str:
        """
        获取文档解析器名称

        Returns:
            str: 文档解析器名称
        """
        pass

    @abstractmethod
    def create(self, **kwargs) -> BasePdfConverter:
        """
        构建文档解析器

        Args:
            **kwargs: 其他参数

        Returns:
            BasePdfConverter: 文档解析器
        """
        pass
