from abc import ABC, abstractmethod
from enum import Enum


class LocalStorageType(Enum):
    """
    本地存储类型，值和枚举名称相同
        TMP: 临时目录，用于存储临时文件
    """
    TMP = "TMP"


class BaseLocalStorageHelper(ABC):

    @abstractmethod
    def store(self,
              storage_type: LocalStorageType,
              filepath: str,
              data: bytes | str,
              cover: bool = False,
              parent_require: bool = True,
              ) -> None:
        """
        存储数据到本地

        Args:
            storage_type: 存储类型
            filepath: 文件路径
            data: 数据
            cover: 是否覆盖已有的数据，默认False
            parent_require: 是否要求父目录存在，默认True

        """
        pass

    @abstractmethod
    def load(self,
             storage_type: LocalStorageType,
             filepath: str,
             with_bytes: bool = True,
             ) -> bytes | str:
        """
        加载数据

        Args:
            storage_type: 存储类型
            filepath: 文件路径
            with_bytes: 是否以字节形式返回数据，默认True。否则返回字符串

        Returns:
            数据，字节或字符串

        """
        pass

    @abstractmethod
    def delete(self,
               storage_type: LocalStorageType,
               filepath: str,
               no_child_require: bool = True,
               ) -> None:
        """
        删除文件

        Args:
            storage_type: 存储类型
            filepath: 文件路径
            no_child_require: 如果是目录，是否要求目录下没有子文件/目录，默认True

        """
        pass

    @abstractmethod
    def get_local_path(self,
                       storage_type: LocalStorageType,
                       filepath: str,
                       ) -> str:
        """
        获取文件的本地路径

        Args:
            storage_type: 存储类型
            filepath: 文件路径

        Returns:
            文件的本地路径

        """
        pass


class BaseLocalStorageHelperBuilder(ABC):
    @abstractmethod
    def name(self) -> str:
        """
        返回本地存储助手提供器的名称
        """
        pass

    @abstractmethod
    def create(self, **kwargs) -> BaseLocalStorageHelper:
        """
        获取指定名称的本地存储助手实例。

        Returns:
            对应的本地存储助手实例。

        """
        pass
