from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.enums import FileVisibility
from app.db.models.file import File


class FileRepository:
    """Data access layer for the files table."""

    def create(
        self,
        session: Session,
        *,
        user_id: int,
        visibility: FileVisibility,
        file_name: str,
        object_key: str,
        file_size: int,
        content_type: str,
    ) -> File:
        file_obj = File(
            user_id=user_id,
            visibility=int(visibility),
            file_name=file_name,
            object_key=object_key,
            file_size=file_size,
            content_type=content_type,
            is_deleted=0,
        )
        session.add(file_obj)
        session.flush()
        return file_obj

    def get_active_by_id(self, session: Session, file_id: int) -> File | None:
        stmt = select(File).where(
            File.file_id == file_id,
            File.is_deleted == 0,
        )
        return session.execute(stmt).scalar_one_or_none()

    def list_by_user(
        self,
        session: Session,
        *,
        user_id: int,
        visibility: FileVisibility,
        offset: int = 0,
        limit: int = 20,
        keyword: str | None = None,
    ) -> tuple[list[File], int]:
        # Uses idx_files_user_vis_del_created (user_id, visibility, is_deleted, created_at)
        filters = [
            File.user_id == user_id,
            File.visibility == int(visibility),
            File.is_deleted == 0,
        ]
        if keyword:
            cleaned_kw = keyword.strip()
            if cleaned_kw:
                filters.append(File.file_name.contains(cleaned_kw, autoescape=True))

        count_stmt = select(func.count(File.file_id)).where(*filters)
        total = int(session.execute(count_stmt).scalar_one())

        list_stmt = (
            select(File)
            .where(*filters)
            .order_by(File.created_at.desc(), File.file_id.desc())
            .offset(offset)
            .limit(limit)
        )
        items = list(session.execute(list_stmt).scalars().all())
        return items, total

    def soft_delete(self, session: Session, file_id: int, deleted_at: datetime) -> bool:
        stmt = (
            update(File)
            .where(
                File.file_id == file_id,
                File.is_deleted == 0,
            )
            .values(
                is_deleted=1,
                deleted_at=deleted_at,
            )
        )
        result = session.execute(stmt)
        return (result.rowcount or 0) > 0
