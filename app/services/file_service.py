from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.enums import FileVisibility, UserRole, visibility_to_bucket_type
from app.core.exceptions import AIPackException, StatusCode
from app.db.models.file import File
from app.repositories.file_repo import FileRepository
from app.storage.interface import BaseObjectStorage


@dataclass(frozen=True, slots=True)
class FileListResult:
    items: list[File]
    total: int
    offset: int
    limit: int


@dataclass(frozen=True, slots=True)
class DownloadUrlResult:
    download_url: str
    file_name: str
    expires_in: int | None


class FileService:
    """File listing, authorized download link generation, and soft deletion use cases."""

    def __init__(
        self,
        settings: Settings,
        storage: BaseObjectStorage,
        file_repo: FileRepository | None = None,
    ) -> None:
        self._settings = settings
        self._storage = storage
        self._file_repo = file_repo or FileRepository()

    def list_files(
        self,
        session: Session,
        *,
        user_id: int,
        visibility: FileVisibility,
        offset: int = 0,
        limit: int = 20,
        keyword: str | None = None,
    ) -> FileListResult:
        if offset < 0 or limit < 1 or limit > 100:
            raise AIPackException(StatusCode.BAD_REQUEST, message="Invalid pagination parameters")

        items, total = self._file_repo.list_by_user(
            session,
            user_id=user_id,
            visibility=visibility,
            offset=offset,
            limit=limit,
            keyword=keyword,
        )
        return FileListResult(items=items, total=total, offset=offset, limit=limit)

    def get_download_url(
        self,
        session: Session,
        *,
        user_id: int,
        role: UserRole,
        file_id: int,
    ) -> DownloadUrlResult:
        file_obj = self._file_repo.get_active_by_id(session, file_id)
        if file_obj is None:
            raise AIPackException(StatusCode.FILE_NOT_FOUND)

        visibility = FileVisibility(file_obj.visibility)
        bucket_type = visibility_to_bucket_type(visibility)

        if visibility == FileVisibility.PRIVATE:
            if file_obj.user_id != user_id and role != UserRole.ADMIN:
                raise AIPackException(StatusCode.ACCESS_DENIED)
            expires_in = self._settings.upload_policy.download_ttl_seconds
            url = self._storage.generate_download_url(
                bucket_type=bucket_type,
                object_key=file_obj.object_key,
                filename=file_obj.file_name,
                expires_in=expires_in,
            )
            return DownloadUrlResult(download_url=url, file_name=file_obj.file_name, expires_in=expires_in)

        url = self._storage.get_public_url(bucket_type=bucket_type, object_key=file_obj.object_key)
        return DownloadUrlResult(download_url=url, file_name=file_obj.file_name, expires_in=None)

    def soft_delete_file(
        self,
        session: Session,
        *,
        user_id: int,
        role: UserRole,
        file_id: int,
    ) -> None:
        file_obj = self._file_repo.get_active_by_id(session, file_id)
        if file_obj is None:
            raise AIPackException(StatusCode.FILE_NOT_FOUND)

        if file_obj.user_id != user_id and role != UserRole.ADMIN:
            raise AIPackException(StatusCode.ACCESS_DENIED)

        self._file_repo.soft_delete(session, file_id, deleted_at=datetime.now(UTC))
        session.commit()
