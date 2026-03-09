from abc import ABC, abstractmethod

from langchain_core.language_models import BaseChatModel


class BaseLLMBuilder(ABC):
    @abstractmethod
    def name(self) -> str:
        """
        返回llm组的名称
        """
        pass

    @abstractmethod
    def create(self) -> BaseChatModel:
        """
        创建并返回一个BaseChatModel实例
        """
        pass
