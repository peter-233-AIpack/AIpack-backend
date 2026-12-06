import datetime as dt
from abc import ABC, abstractmethod
from typing import Any, overload
from types import EllipsisType
from pydantic import BaseModel, ConfigDict

from utils.misc.const import DoT


class UserDo(BaseModel):
    user_id: int
    username: str
    email: str
    gender: int
    password_hash: str
    created_at: dt.datetime
    is_deleted: int
    role: int

    model_config = ConfigDict(from_attributes=True)


class FilesDo(BaseModel):
    file_id: int
    user_id: int
    is_public: int
    file_name: str
    file_path: str
    created_at: dt.datetime
    is_deleted: int
    cos_cleanup_completed_at: dt.datetime | None

    model_config = ConfigDict(from_attributes=True)


class ArchivesDo(BaseModel):
    archive_id: int
    user_id: int
    ai_name: str
    request_id: str
    file_name: str
    file_path: str
    created_at: dt.datetime
    is_deleted: int

    model_config = ConfigDict(from_attributes=True)


class ResultsDo(BaseModel):
    result_id: int
    user_id: int
    ai_name: str
    request_id: str
    file_name: str
    file_path: str
    created_at: dt.datetime
    is_deleted: int

    model_config = ConfigDict(from_attributes=True)


class RequestsDo(BaseModel):
    id: int
    request_id: str
    user_id: int
    status: int
    begin: str
    begin_ainame: str | None
    created_at: dt.datetime
    completed_at: dt.datetime | None
    errors: str | None = None
    is_deleted: int
    is_root: int
    parent: str | None
    root: str | None

    model_config = ConfigDict(from_attributes=True)


class UploadsDo(BaseModel):
    id: int
    upload_path: str
    user_id: int
    is_public: int
    origin_name: str
    created_at: dt.datetime
    status: int

    model_config = ConfigDict(from_attributes=True)


@overload
def to_do(do_cls: type[DoT], orm_obj: None) -> None: ...


@overload
def to_do(do_cls: type[DoT], orm_obj: Any) -> DoT: ...


def to_do(do_cls: type[DoT], orm_obj: Any | None) -> DoT | None:
    if orm_obj is None:
        return None
    return do_cls.model_validate(orm_obj, from_attributes=True)


def to_do_list(do_cls: type[DoT], orm_objs: list[Any]) -> list[DoT]:
    results =  [to_do(do_cls, orm_obj) for orm_obj in orm_objs]
    final_results = [result for result in results if result is not None]
    return final_results


class Gender:
    UNKNOWN = 0
    MALE = 1
    FEMALE = 2


class Bool:
    FALSE = 0
    TRUE = 1


class RequestStatus:
    PENDING = 0
    RUNNING = 1
    COMPLETED = 2
    FAILED = 3
    CANCELLED = 4


class UploadStatus:
    UPLOADING = 0
    COMPLETED = 1
    FAILED = 2


class Role:
    ADMIN = 1
    CLIENT = 2


class BaseDbStorageHelper(ABC):
    # User Table
    @abstractmethod
    def create_user(self,
                    username: str,
                    email: str,
                    password_hash: str,
                    gender: int = Gender.UNKNOWN,
                    role: int = Role.CLIENT,
                    ) -> UserDo:
        """
        数据库创建新用户

        Args:
            username: 用户名
            email: 邮箱
            password_hash: 密码加密后的值
            gender: 性别，默认未知
            role: 用户角色

        Returns:
            新用户对象，和具体的数据库驱动定义类相关

        """
        pass

    @abstractmethod
    def get_user_by_id(self,
                       user_id: int) -> UserDo:
        """
        根据用户ID获取用户

        Args:
            user_id:

        Returns:
            用户对象，和具体的数据库驱动定义类相关

        """
        pass

    @abstractmethod
    def get_user_by_email(self,
                          email: str) -> UserDo:
        """
        根据邮箱获取用户

        Args:
            email: 用户邮箱

        Returns:
            用户对象，和具体的数据库驱动定义类相关

        """
        pass

    @abstractmethod
    def delete_user(self,
                    user_id: int) -> bool:
        """
        删除用户

        Args:
            user_id: 用户ID

        Returns:
            是否删除成功。
            删除成功当且仅当用户存在且之前没有被删除。

        """
        pass

    # File Table
    @abstractmethod
    def create_file(self,
                    user_id: int,
                    filename: str,
                    filepath: str,
                    is_public: int,
                    ) -> FilesDo:
        """
        数据库创建新文件

        Args:
            user_id: 用户ID
            filename: 文件名，表示这个文件原本的名称
            filepath: 文件路径，表示这个文件在COS对应目录中的文件名
            is_public: 是否公开

        Returns:
            新文件对象，和具体的数据库驱动定义类相关

        """
        pass

    @abstractmethod
    def get_file_by_id(self,
                       file_id: int) -> FilesDo:
        """

        根据文件ID获取文件

        Args:
            file_id: 文件ID

        Returns:
            文件对象，和具体的数据库驱动定义类相关

        """

    @abstractmethod
    def delete_file(self,
                    file_id: int) -> bool:
        """
        删除文件

        Args:
            file_id: 文件ID

        Returns:
            是否删除成功。
            删除成功当且仅当文件存在且之前没有被删除。

        """
        pass

    @abstractmethod
    def mark_cos_cleanup_complete(self,
                                  file_id: int) -> bool:
        """
        标记文件COS清理完成

        Args:
            file_id: 文件ID

        Returns:
            是否标记成功。
            标记成功当且仅当文件存在且之前没有被标记。

        """
        pass

    @abstractmethod
    def get_files(self,
                  user_id: int | EllipsisType = ...,
                  is_public: int | EllipsisType = ...,
                  cos_cleanup_completed_at_null: bool | EllipsisType = ...,
                  is_deleted: int | EllipsisType = ...,
                  created_at_desc: bool | EllipsisType = ...,
                  skip: int = 0,
                  limit: int = 100,
                  ) -> list[FilesDo]:
        """
        获取用户文件列表

            user_id: 用户ID
            is_public: 是否公开，默认获取所有文件
            cos_cleanup_completed_at_null: 是否获取COS清理完成时间为空的文件，默认获取所有文件
            is_deleted: 是否获取已删除文件，默认获取所有文件
            created_at_desc: 是否按创建时间降序排序，默认不排序
            skip: 跳过的文件数量，默认从0开始
            limit: 返回的文件数量，默认最多100个

        Returns:
            文件对象列表，和具体的数据库驱动定义类相关

        """
        pass

    # Archive Table
    @abstractmethod
    def create_archive(self,
                       user_id: int,
                       ai_name: str,
                       request_id: str,
                       filename: str,
                       filepath: str,
                       ) -> ArchivesDo:
        """
        数据库创建新归档记录

        Args:
            user_id: 用户ID
            ai_name: AI名称
            request_id: 请求ID
            filename: 文件名，表示这个文件原本的名称
            filepath: 文件路径，表示这个文件在COS对应目录中的文件名

        Returns:
            新归档记录对象，和具体的数据库驱动定义类相关

        """
        pass

    @abstractmethod
    def get_archive_by_id(self,
                          archive_id: int) -> ArchivesDo:
        """
        根据归档记录ID获取归档记录

        Args:
            archive_id: 归档记录ID

        Returns:
            归档记录对象，和具体的数据库驱动定义类相关

        """
        pass

    @abstractmethod
    def get_archives(self,
                     user_id: int | EllipsisType = ...,
                     ai_name: str | EllipsisType = ...,
                     request_id: str | EllipsisType = ...,
                     is_deleted: int | EllipsisType = ...,
                     created_at_desc: bool | EllipsisType = ...,
                     skip: int = 0,
                     limit: int = 100,
                     ) -> list[ArchivesDo]:
        """
        获取归档记录列表

        Args:
            user_id: 用户ID，默认获取所有用户的归档记录
            ai_name: AI名称，默认获取所有AI的归档记录
            request_id: 请求ID，默认获取所有请求的归档记录
            is_deleted: 是否获取已删除归档记录，默认获取所有归档记录
            created_at_desc: 是否按创建时间降序排序，默认不排序
            skip: 跳过的归档记录数量，默认从0开始
            limit: 返回的归档记录数量，默认最多100个

        Returns:
            归档记录对象列表，和具体的数据库驱动定义类相关

        """
        pass

    # Result Table
    @abstractmethod
    def create_result(self,
                      user_id: int,
                      ai_name: str,
                      request_id: str,
                      filename: str,
                      filepath: str,
                      ) -> ResultsDo:
        """
        数据库创建新结果记录

        Args:
            user_id: 用户ID
            ai_name: AI名称
            request_id: 请求ID
            filename: 文件名，表示这个文件原本的名称
            filepath: 文件路径，表示这个文件在COS对应目录中的文件名

        Returns:
            新结果记录对象，和具体的数据库驱动定义类相关
        """
        pass

    @abstractmethod
    def get_result_by_id(self,
                         result_id: int) -> ResultsDo:
        """
        根据结果记录ID获取结果记录

        Args:
            result_id: 结果记录ID

        Returns:
            结果记录对象，和具体的数据库驱动定义类相关

        """
        pass

    @abstractmethod
    def get_results(self,
                    user_id: int | EllipsisType = ...,
                    ai_name: str | EllipsisType = ...,
                    request_id: str | EllipsisType = ...,
                    is_deleted: int | EllipsisType = ...,
                    created_at_desc: bool | EllipsisType = ...,
                    skip: int = 0,
                    limit: int = 100,
                    ) -> list[ResultsDo]:
        """
        获取结果记录列表

        Args:
            user_id: 用户ID，默认获取所有用户的结果记录
            ai_name: AI名称，默认获取所有AI的结果记录
            request_id: 请求ID，默认获取所有请求的结果记录
            is_deleted: 是否获取已删除结果记录，默认获取所有结果记录
            created_at_desc: 是否按创建时间降序排序，默认不排序
            skip: 跳过的结果记录数量，默认从0开始
            limit: 返回的结果记录数量，默认最多100个

        Returns:
            结果记录对象列表，和具体的数据库驱动定义类相关

        """
        pass

    # Request Table
    @abstractmethod
    def create_request(self,
                       user_id: int,
                       request_id: str,
                       status: int,
                       begin: BaseModel,
                       begin_ai_name: str,
                       root: str,
                       parent: str,
                       ) -> RequestsDo:
        """
        数据库创建新请求记录

        Args:
            user_id: 用户ID
            request_id: 请求ID
            status: 请求状态
            begin: 开始的状态字符串
            begin_ai_name: AI名称
            root: 根请求ID
            parent: 父请求ID

        Returns:
            新请求记录对象，和具体的数据库驱动定义类相关

        """
        pass

    @abstractmethod
    def get_request_by_id(self,
                          db_id: int) -> RequestsDo:
        """
        根据请求记录ID获取请求记录

        Args:
            db_id: 请求记录ID

        Returns:
            请求记录对象，和具体的数据库驱动定义类相关

        """
        pass

    @abstractmethod
    def get_requests(self,
                     user_id: int | EllipsisType = ...,
                     begin_ai_name: str | EllipsisType = ...,
                     is_deleted: int | EllipsisType = ...,
                     is_root: int | EllipsisType = ...,
                     root: str | EllipsisType = ...,
                     parent: str | EllipsisType = ...,
                     request_id: str | EllipsisType = ...,
                     status: int | EllipsisType = ...,
                     created_at_desc: bool | EllipsisType = ...,
                     skip: int = 0,
                     limit: int = 100,
                     ) -> list[RequestsDo]:
        """
        获取请求记录列表

        Args:
            user_id: 用户ID，默认获取所有用户的请求记录
            begin_ai_name: AI名称，默认获取所有AI的请求记录
            is_deleted: 是否获取已删除请求记录，默认获取所有请求记录
            is_root: 是否获取根请求记录，默认获取所有请求记录
            root: 根请求ID，默认获取所有根请求的记录
            parent: 父请求ID，默认获取所有父请求的记录
            request_id: 请求ID，默认获取所有请求的记录
            status: 请求状态，默认获取所有状态的记录
            created_at_desc: 是否按创建时间降序排序，默认不排序
            skip: 跳过的请求记录数量，默认从0开始
            limit: 返回的请求记录数量，默认最多100个

        Returns:
            请求记录对象列表，和具体的数据库驱动定义类相关

        """
        pass

    @abstractmethod
    def update_request_status_and_completed_at(self,
                                               db_id: int,
                                               status: int,
                                               errors: str | None = None,
                                               ) -> RequestsDo:
        """
        更新请求记录的状态和完成时间

        Args:
            db_id: 请求记录ID
            status: 请求状态
            errors: 错误信息，默认None

        Returns:
            更新后的请求记录对象，和具体的数据库驱动定义类相关

        """
        pass

    # Upload Table
    @abstractmethod
    def create_upload(self,
                      upload_path: str,
                      user_id: int,
                      origin_name: str,
                      is_public: int,
                      ) -> UploadsDo:
        """
        创建上传记录

        Args:
            upload_path: 上传文件的key
            user_id: 用户ID
            origin_name: 原始文件名
            is_public: 是否公开，0为不公开，1为公开

        Returns:
            新上传记录对象，和具体的数据库驱动定义类相关

        """
        pass

    @abstractmethod
    def get_upload_by_id(self,
                         db_id: int) -> UploadsDo:
        """
        根据上传记录ID获取上传记录

        Args:
            db_id: 上传记录ID

        Returns:
            上传记录对象，和具体的数据库驱动定义类相关

        """
        pass

    @abstractmethod
    def get_upload_by_path(self,
                           upload_path: str) -> UploadsDo:
        """
        根据上传文件的key获取上传记录

        Args:
            upload_path: 上传文件的key

        Returns:
            上传记录对象，和具体的数据库驱动定义类相关

        """
        pass

    @abstractmethod
    def update_status_by_id(self,
                            db_id: int,
                            status: int,
                            ) -> UploadsDo:
        """
        根据上传记录ID更新上传记录的公开状态

        Args:
            db_id: 上传记录ID
            status: 任务状态

        Returns:
            更新后的上传记录对象，和具体的数据库驱动定义类相关

        """
        pass

    @abstractmethod
    def update_status_by_path(self,
                              upload_path: str,
                              status: int,
                              ) -> UploadsDo:
        """
        根据上传文件的key更新上传记录的公开状态

        Args:
            upload_path: 上传文件的key
            status: 任务状态

        Returns:
            更新后的上传记录对象，和具体的数据库驱动定义类相关

        """
        pass


class BaseDbStorageHelperBuilder(ABC):
    @abstractmethod
    def name(self) -> str:
        """
        获取数据库助手名称
        """
        pass

    @abstractmethod
    def create(self, **kwargs) -> BaseDbStorageHelper:
        """
        创建数据库助手实例
        """
        pass
