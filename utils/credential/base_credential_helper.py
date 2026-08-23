from abc import ABC, abstractmethod
import datetime as dt

from pydantic import BaseModel, Field


class Cred(BaseModel):
    secret_key: str = Field(default="", description="密钥")
    secret_id: str = Field(default="", description="密钥ID")
    token: str = Field(default="", description="临时凭证")
    expired_unix: int = Field(default=0, description="临时凭证过期时间(UNIX时间戳)")
    expired_datetime: str = Field(default=dt.datetime.min, description="临时凭证过期时间(日期时间字符串)")


class BaseCredentialHelper(ABC):
    def __init__(self, **kwargs):
        pass

    @abstractmethod
    def get_credential(self, **kwargs) -> Cred:
        """
        获取临时凭证

        Args:
            **kwargs: 凭证参数

        Returns:
            Cred: 临时凭证
        """
        pass


class BaseCredentialHelperBuilder(ABC):
    @abstractmethod
    def name(self) -> str:
        """
        获取构建器名称

        Returns:
            str: 构建器名称
        """
        pass

    @abstractmethod
    def create(self, **kwargs) -> BaseCredentialHelper:
        """
        构建凭证助手
        Args:
            **kwargs: 其他参数，会被传递给凭证助手的构造函数

        Returns:
            BaseCredentialHelper: 凭证助手
        """
        pass
