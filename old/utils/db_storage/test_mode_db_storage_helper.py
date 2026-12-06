import datetime as dt
import itertools
from typing import override

from pydantic import BaseModel

from utils.db_storage.base_db_storage_helper import (
    ArchivesDo,
    BaseDbStorageHelper,
    BaseDbStorageHelperBuilder,
    Bool,
    FilesDo,
    Gender,
    RequestsDo,
    RequestStatus,
    ResultsDo,
    Role,
    UploadsDo,
    UploadStatus,
    UserDo,
)


class TestModeDbStorageHelper(BaseDbStorageHelper):
    """纯内存 DB，用于本地调试（deterministic，无外部依赖）。"""

    def __init__(self, **kwargs):
        self._user_id_seq = itertools.count(1)
        self._file_id_seq = itertools.count(1)
        self._archive_id_seq = itertools.count(1)
        self._result_id_seq = itertools.count(1)
        self._request_db_id_seq = itertools.count(1)
        self._upload_db_id_seq = itertools.count(1)
        self._time_seq = itertools.count(0)

        self._users: dict[int, UserDo] = {}
        self._files: dict[int, FilesDo] = {}
        self._archives: dict[int, ArchivesDo] = {}
        self._results: dict[int, ResultsDo] = {}
        self._requests: dict[int, RequestsDo] = {}
        self._uploads: dict[int, UploadsDo] = {}
        self._uploads_by_path: dict[str, int] = {}

    def _now(self) -> dt.datetime:
        base = dt.datetime(2000, 1, 1, tzinfo=dt.UTC)
        return base + dt.timedelta(seconds=next(self._time_seq))

    # User Table
    @override
    def create_user(self,
                    username: str,
                    email: str,
                    password_hash: str,
                    gender: int = Gender.UNKNOWN,
                    role: int = Role.CLIENT,
                    ) -> UserDo:
        user_id = next(self._user_id_seq)
        user = UserDo(
            user_id=user_id,
            username=username,
            email=email,
            gender=gender,
            password_hash=password_hash,
            created_at=self._now(),
            is_deleted=Bool.FALSE,
            role=role,
        )
        self._users[user_id] = user
        return user

    @override
    def get_user_by_id(self, user_id: int) -> UserDo:
        return self._users.get(user_id)

    @override
    def get_user_by_email(self, email: str) -> UserDo:
        for user in self._users.values():
            if user.email == email:
                return user
        return None

    @override
    def delete_user(self, user_id: int) -> bool:
        user = self._users.get(user_id)
        if user is None:
            return False
        self._users[user_id] = user.model_copy(update={"is_deleted": Bool.TRUE})
        return True

    # File Table
    @override
    def create_file(self, user_id: int, filename: str, filepath: str, is_public: int) -> FilesDo:
        file_id = next(self._file_id_seq)
        file_do = FilesDo(
            file_id=file_id,
            user_id=user_id,
            is_public=is_public,
            file_name=filename,
            file_path=filepath,
            created_at=self._now(),
            is_deleted=Bool.FALSE,
            cos_cleanup_completed_at=None,
        )
        self._files[file_id] = file_do
        return file_do

    @override
    def get_file_by_id(self, file_id: int) -> FilesDo:
        return self._files.get(file_id)

    @override
    def delete_file(self, file_id: int) -> bool:
        f = self._files.get(file_id)
        if f is None:
            return False
        self._files[file_id] = f.model_copy(update={"is_deleted": Bool.TRUE})
        return True

    @override
    def mark_cos_cleanup_complete(self, file_id: int) -> bool:
        f = self._files.get(file_id)
        if f is None:
            return False
        if f.cos_cleanup_completed_at is not None:
            return False
        self._files[file_id] = f.model_copy(update={"cos_cleanup_completed_at": self._now()})
        return True

    @override
    def get_files(self,
                  user_id: int = ...,
                  is_public: int = ...,
                  cos_cleanup_completed_at_null: bool = ...,
                  is_deleted: int = ...,
                  created_at_desc: bool = ...,
                  skip: int = 0,
                  limit: int = 100,
                  ) -> list[FilesDo]:
        items = list(self._files.values())
        if user_id is not ...:
            items = [x for x in items if x.user_id == user_id]
        if is_public is not ...:
            items = [x for x in items if x.is_public == is_public]
        if cos_cleanup_completed_at_null is not ...:
            if cos_cleanup_completed_at_null:
                items = [x for x in items if x.cos_cleanup_completed_at is None]
            else:
                items = [x for x in items if x.cos_cleanup_completed_at is not None]
        if is_deleted is not ...:
            items = [x for x in items if x.is_deleted == is_deleted]

        if created_at_desc is not ...:
            items.sort(key=lambda x: x.created_at, reverse=bool(created_at_desc))

        return items[skip: skip + limit]

    # Archive Table
    @override
    def create_archive(self, user_id: int, ai_name: str, request_id: str, filename: str, filepath: str) -> ArchivesDo:
        archive_id = next(self._archive_id_seq)
        archive = ArchivesDo(
            archive_id=archive_id,
            user_id=user_id,
            ai_name=ai_name,
            request_id=request_id,
            file_name=filename,
            file_path=filepath,
            created_at=self._now(),
            is_deleted=Bool.FALSE,
        )
        self._archives[archive_id] = archive
        return archive

    @override
    def get_archive_by_id(self, archive_id: int) -> ArchivesDo:
        return self._archives.get(archive_id)

    @override
    def get_archives(self,
                     user_id: int = ...,
                     ai_name: str = ...,
                     request_id: str = ...,
                     is_deleted: int = ...,
                     created_at_desc: bool = ...,
                     skip: int = 0,
                     limit: int = 100,
                     ) -> list[ArchivesDo]:
        items = list(self._archives.values())
        if user_id is not ...:
            items = [x for x in items if x.user_id == user_id]
        if ai_name is not ...:
            items = [x for x in items if x.ai_name == ai_name]
        if request_id is not ...:
            items = [x for x in items if x.request_id == request_id]
        if is_deleted is not ...:
            items = [x for x in items if x.is_deleted == is_deleted]

        if created_at_desc is not ...:
            items.sort(key=lambda x: x.created_at, reverse=bool(created_at_desc))

        return items[skip: skip + limit]

    # Result Table
    @override
    def create_result(self, user_id: int, ai_name: str, request_id: str, filename: str, filepath: str) -> ResultsDo:
        result_id = next(self._result_id_seq)
        result = ResultsDo(
            result_id=result_id,
            user_id=user_id,
            ai_name=ai_name,
            request_id=request_id,
            file_name=filename,
            file_path=filepath,
            created_at=self._now(),
            is_deleted=Bool.FALSE,
        )
        self._results[result_id] = result
        return result

    @override
    def get_result_by_id(self, result_id: int) -> ResultsDo:
        return self._results.get(result_id)

    @override
    def get_results(self,
                    user_id: int = ...,
                    ai_name: str = ...,
                    request_id: str = ...,
                    is_deleted: int = ...,
                    created_at_desc: bool = ...,
                    skip: int = 0,
                    limit: int = 100,
                    ) -> list[ResultsDo]:
        items = list(self._results.values())
        if user_id is not ...:
            items = [x for x in items if x.user_id == user_id]
        if ai_name is not ...:
            items = [x for x in items if x.ai_name == ai_name]
        if request_id is not ...:
            items = [x for x in items if x.request_id == request_id]
        if is_deleted is not ...:
            items = [x for x in items if x.is_deleted == is_deleted]

        if created_at_desc is not ...:
            items.sort(key=lambda x: x.created_at, reverse=bool(created_at_desc))

        return items[skip: skip + limit]

    # Request Table
    @override
    def create_request(self,
                       user_id: int,
                       request_id: str,
                       status: int,
                       begin: BaseModel,
                       begin_ai_name: str,
                       root: str,
                       parent: str,
                       ) -> RequestsDo:
        db_id = next(self._request_db_id_seq)
        is_root = Bool.TRUE if request_id == root else Bool.FALSE
        begin_str = begin.model_dump_json(ensure_ascii=False)
        req = RequestsDo(
            id=db_id,
            request_id=request_id,
            user_id=user_id,
            status=status,
            begin=begin_str,
            begin_ainame=begin_ai_name,
            created_at=self._now(),
            completed_at=None,
            errors=None,
            is_deleted=Bool.FALSE,
            is_root=is_root,
            parent=parent,
            root=root,
        )
        self._requests[db_id] = req
        return req

    @override
    def get_request_by_id(self, db_id: int) -> RequestsDo:
        return self._requests.get(db_id)

    @override
    def get_requests(self,
                     user_id: int = ...,
                     begin_ai_name: str = ...,
                     is_deleted: int = ...,
                     is_root: int = ...,
                     root: str = ...,
                     parent: str = ...,
                     request_id: str = ...,
                     status: int = ...,
                     created_at_desc: bool = ...,
                     skip: int = 0,
                     limit: int = 100,
                     ) -> list[RequestsDo]:
        items = list(self._requests.values())
        if user_id is not ...:
            items = [x for x in items if x.user_id == user_id]
        if begin_ai_name is not ...:
            items = [x for x in items if x.begin_ainame == begin_ai_name]
        if is_deleted is not ...:
            items = [x for x in items if x.is_deleted == is_deleted]
        if is_root is not ...:
            items = [x for x in items if x.is_root == is_root]
        if root is not ...:
            items = [x for x in items if x.root == root]
        if parent is not ...:
            items = [x for x in items if x.parent == parent]
        if request_id is not ...:
            items = [x for x in items if x.request_id == request_id]
        if status is not ...:
            items = [x for x in items if x.status == status]
        if created_at_desc is not ...:
            items.sort(key=lambda x: x.created_at, reverse=bool(created_at_desc))
        return items[skip: skip + limit]

    @override
    def update_request_status_and_completed_at(self, db_id: int, status: int, errors: str | None = None) -> RequestsDo:
        req = self._requests.get(db_id)
        if req is None:
            return None

        completed_at = req.completed_at
        if status in (RequestStatus.COMPLETED, RequestStatus.FAILED, RequestStatus.CANCELLED):
            completed_at = self._now()

        update_dict = {
            "status": status,
            "completed_at": completed_at,
        }
        if errors is not None:
            update_dict["errors"] = errors
        elif status == RequestStatus.COMPLETED:
            update_dict["errors"] = None

        self._requests[db_id] = req.model_copy(update=update_dict)
        return self._requests[db_id]

    # Upload Table
    @override
    def create_upload(self, upload_path: str, user_id: int, origin_name: str, is_public: int) -> UploadsDo:
        db_id = next(self._upload_db_id_seq)
        upload = UploadsDo(
            id=db_id,
            upload_path=upload_path,
            user_id=user_id,
            is_public=is_public,
            origin_name=origin_name,
            created_at=self._now(),
            status=UploadStatus.UPLOADING,
        )
        self._uploads[db_id] = upload
        self._uploads_by_path[upload_path] = db_id
        return upload

    @override
    def get_upload_by_id(self, db_id: int) -> UploadsDo:
        return self._uploads.get(db_id)

    @override
    def get_upload_by_path(self, upload_path: str) -> UploadsDo:
        db_id = self._uploads_by_path.get(upload_path)
        if db_id is None:
            return None
        return self._uploads.get(db_id)

    @override
    def update_status_by_id(self, db_id: int, status: int) -> UploadsDo:
        u = self._uploads.get(db_id)
        if u is None:
            return None
        self._uploads[db_id] = u.model_copy(update={"status": status})
        return self._uploads[db_id]

    @override
    def update_status_by_path(self, upload_path: str, status: int) -> UploadsDo:
        db_id = self._uploads_by_path.get(upload_path)
        if db_id is None:
            return None
        return self.update_status_by_id(db_id, status)


helper = TestModeDbStorageHelper()


class TestModeDbStorageHelperBuilder(BaseDbStorageHelperBuilder):
    @override
    def name(self) -> str:
        return "test-mode"

    @override
    def create(self, **kwargs) -> BaseDbStorageHelper:
        return helper
