from abc import ABC, abstractmethod
from langgraph.checkpoint.base import BaseCheckpointSaver


class BaseCheckpointSaverBuilder(ABC):
    @abstractmethod
    def name(self) -> str:
        """
        获取检查点保存器名称
        """
        pass

    @abstractmethod
    def create(self, **kwargs) -> BaseCheckpointSaver:
        """
        创建检查点保存器
        """
        pass
