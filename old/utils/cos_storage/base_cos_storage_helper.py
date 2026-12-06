from abc import ABC, abstractmethod
from enum import Enum
from typing import Callable

from pydantic import BaseModel, Field

from utils.misc.const import MINUTE_SEC, HTTP_METHOD_GET


class CosStorageType(Enum):
    """
    腾讯云对象存储类型，
    分别对应不同的存储桶。
    值和枚举量名称相同。
    """
    RESULT = 'RESULT'
    ARCHIVE = 'ARCHIVE'
    DIRECT = 'DIRECT'
    PRIVATE = 'PRIVATE'


class CosCallbackEventType(Enum):
    """
    腾讯云对象存储回调事件类型。
    值和枚举量名称相同。
    """
    OBJECT_CREATED = 'OBJECT_CREATED'
    UNKNOWN = 'UNKNOWN'

class CosCallbackRecord(BaseModel):
    """
    对象存储的单个回调记录
    """
    cos_obj_url: str = Field(description='对象存储URL', default='')
    cos_obj_meta: dict[str, str] = Field(description='对象元数据', default_factory=dict)
    cos_obj_key: str = Field(description='对象key', default='')
    cos_obj_size: int = Field(description='对象大小', default=0)

    cos_bucket_region: str = Field(description='存储桶区域', default='')
    cos_bucket_type: CosStorageType = Field(description='存储桶类型')
    cos_bucket_appid: str = Field(description='存储桶APPID', default='')

    event_type: CosCallbackEventType = Field(description='事件类型', default=CosCallbackEventType.UNKNOWN)
    event_time: int = Field(description='事件时间戳', default=0)
    req_id: str = Field(description='请求ID', default='')


class CosCallbackInfos(BaseModel):
    """
    对象存储的总体回调信息
    """
    records: list[CosCallbackRecord]


class BaseCosStorageHelper(ABC):
    def get_key(self,
                storage_type: CosStorageType,
                user_id: int,
                ai_name: str,
                filename: str,
                ) -> str:
        """
        返回对象存储中的文件路径。

        Args:
            storage_type: 存储类型。
            user_id: 用户ID。
            ai_name: AI名称。
            filename: 文件名。

        Returns:
            存储对象的key
        """
        if storage_type == CosStorageType.RESULT:
            return f"{user_id}/{ai_name}/{filename}"
        elif storage_type == CosStorageType.ARCHIVE:
            return f"{user_id}/{ai_name}/{filename}"
        elif storage_type == CosStorageType.DIRECT:
            return filename
        elif storage_type == CosStorageType.PRIVATE:
            return f"{user_id}/{filename}"
        else:
            raise ValueError(f'Unknown COS storage type: {storage_type.name}')

    @abstractmethod
    def load(self,
             storage_type: CosStorageType,
             user_id: int,
             ai_name: str,
             filename: str,
             with_bytes: bool = True,
             encoding: str = 'utf-8',
             ) -> bytes | str:
        """
        从对象存储中加载文件内容。

        Args:
            storage_type: 存储类型。
            user_id: 用户ID。
            ai_name: AI名称。
            filename: 文件名。
            with_bytes: 是否以字节形式返回内容。
            encoding: 编码方式。只有当with_bytes为False时生效。

        Returns:
            文件内容，以字节或字符串形式返回。
        """
        pass

    @abstractmethod
    def download(self,
                 storage_type: CosStorageType,
                 user_id: int,
                 ai_name: str,
                 filename: str,
                 local_path: str,
                 ) -> None:
        """
        从对象存储中下载文件到本地路径。

        Args:
            storage_type: 存储类型。
            user_id: 用户ID。
            ai_name: AI名称。
            filename: 文件名。
            local_path: 本地路径。
        """
        pass

    @abstractmethod
    def store(self,
              storage_type: CosStorageType,
              user_id: int,
              ai_name: str,
              filename: str,
              *,
              data: bytes | str = None,
              data_local_path: str = None,
              callback: Callable[[int, int], None] | None = None,
              ) -> None:
        """
        向对象存储中存储文件内容。

        Args:
            storage_type: 存储类型。
            user_id: 用户ID。
            ai_name: AI名称。
            filename: 文件名。
            data: 文件内容，以字节或字符串形式提供。
            data_local_path: 本地文件路径。只有当data为None时生效。
            callback: 进度回调函数，用于报告上传进度。默认值为None。仅用于data_local_path。
        """
        pass

    @abstractmethod
    def delete(self,
               storage_type: CosStorageType,
               user_id: int,
               ai_name: str,
               filename: str,
               ) -> None:
        """
        删除对象存储中的文件。

        Args:
            storage_type: 存储类型。
            user_id: 用户ID。
            ai_name: AI名称。
            filename: 文件名。
        """
        pass

    @abstractmethod
    def get_url(self,
                storage_type: CosStorageType,
                user_id: int,
                ai_name: str,
                filename: str,
                hostname: str = None,
                ) -> str:
        """
        获取对象存储中的文件URL。

        Args:
            storage_type: 存储类型。
            user_id: 用户ID。
            ai_name: AI名称。
            filename: 文件名。
            hostname: 主机名。默认值为None。

        Returns:
            文件URL。

        """
        pass

    @abstractmethod
    def get_presigned_url(self,
                          storage_type: CosStorageType,
                          user_id: int,
                          ai_name: str,
                          filename: str,
                          expires: int = 10 * MINUTE_SEC,
                          method: str = HTTP_METHOD_GET,
                          **kwargs,
                          ) -> str:
        """
        获取对象存储中的文件预签名URL。

        Args:
            storage_type: 存储类型。
            user_id: 用户ID。
            ai_name: AI名称。
            filename: 文件名。
            expires: 过期时间，单位为秒。默认值为10分钟。
            method: HTTP方法。默认值为GET。
            **kwargs: 其他参数。

        Returns:
            文件预签名URL。

        """
        pass

    @abstractmethod
    def parse_callback_msg(self, data: bytes | str | dict) -> CosCallbackInfos:
        """
        解析对象存储回调消息。

        Args:
            data: 回调消息数据，以字节或字符串或字典格式形式提供。

        Returns:
            解析后的回调信息。
        """
        pass


class BaseCosStorageHelperBuilder(ABC):
    def __init__(self, **kwargs):
        pass

    @abstractmethod
    def name(self) -> str:
        """
        返回构建器名称。

        Returns:
            构建器名称。
        """
        pass

    @abstractmethod
    def create(self, **kwargs) -> BaseCosStorageHelper:
        """
        创建对象存储助手实例。

        Args:
            **kwargs: 其他参数。会被传递给对象存储助手的构造函数。

        Returns:
            对象存储助手实例。
        """
        pass
