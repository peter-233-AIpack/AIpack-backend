from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.enums import FileVisibility, UploadMode, UploadStatus
from app.db.models.upload import Upload


class UploadRepository:
    """Data access layer for the uploads table."""

    def create(
        self,
        session: Session,
        *,
        user_id: int,
        visibility: FileVisibility,
        object_key: str,
        origin_name: str,
        expected_size: int,
        content_type: str,
        upload_mode: UploadMode,
        provider_upload_id: str,
        expires_at: datetime,
    ) -> Upload:
        upload = Upload(
            user_id=user_id,
            visibility=int(visibility),
            object_key=object_key,
            origin_name=origin_name,
            expected_size=expected_size,
            content_type=content_type,
            upload_mode=int(upload_mode),
            provider_upload_id=provider_upload_id,
            status=int(UploadStatus.UPLOADING),
            expires_at=expires_at,
        )
        session.add(upload)
        session.flush()
        return upload

    def get_by_id(self, session: Session, upload_id: int) -> Upload | None:
        stmt = select(Upload).where(Upload.upload_id == upload_id)
        return session.execute(stmt).scalar_one_or_none()

    def get_by_key_and_visibility(
        self,
        session: Session,
        object_key: str,
        visibility: FileVisibility,
    ) -> Upload | None:
        # Uses uk_uploads_object_key_visibility (object_key, visibility)
        stmt = select(Upload).where(
            Upload.object_key == object_key,
            Upload.visibility == int(visibility),
        )
        return session.execute(stmt).scalar_one_or_none()

    def mark_completed_if_uploading(
        self,
        session: Session,
        upload_id: int,
        completed_at: datetime,
    ) -> bool:
        stmt = (
            update(Upload)
            .where(
                Upload.upload_id == upload_id,
                Upload.status == int(UploadStatus.UPLOADING),
            )
            .values(
                status=int(UploadStatus.COMPLETED),
                completed_at=completed_at,
            )
        )
        result = session.execute(stmt)
        return (result.rowcount or 0) == 1

    def mark_completed_by_key_if_uploading(
        self,
        session: Session,
        object_key: str,
        visibility: FileVisibility,
        completed_at: datetime,
    ) -> Upload | None:
        # Atomic conditional update to guarantee webhook idempotency
        stmt = (
            update(Upload)
            .where(
                Upload.object_key == object_key,
                Upload.visibility == int(visibility),
                Upload.status == int(UploadStatus.UPLOADING),
            )
            .values(
                status=int(UploadStatus.COMPLETED),
                completed_at=completed_at,
            )
        )
        result = session.execute(stmt)
        if (result.rowcount or 0) != 1:
            return None
        return self.get_by_key_and_visibility(session, object_key, visibility)

    def count_active_by_user(self, session: Session, user_id: int) -> int:
        # Uses idx_uploads_user_status_created (user_id, status, created_at)
        stmt = select(func.count(Upload.upload_id)).where(
            Upload.user_id == user_id,
            Upload.status == int(UploadStatus.UPLOADING),
        )
        return int(session.execute(stmt).scalar_one())

    def list_by_user(
        self,
        session: Session,
        user_id: int,
        status: UploadStatus | None = None,
        offset: int = 0,
        limit: int = 20,
    ) -> list[Upload]:
        # Uses idx_uploads_user_status_created (user_id, status, created_at)
        stmt = select(Upload).where(Upload.user_id == user_id)
        if status is not None:
            stmt = stmt.where(Upload.status == int(status))
        stmt = stmt.order_by(Upload.created_at.desc(), Upload.upload_id.desc()).offset(offset).limit(limit)
        return list(session.execute(stmt).scalars().all())
