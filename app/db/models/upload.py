from datetime import UTC, datetime

from sqlalchemy import DateTime, Index, String, desc, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.constants import AUTO_INCREMENT_START
from app.core.enums import FileVisibility, UploadMode, UploadStatus
from app.db.base import Base, BigIntPK, UnsignedBigInt, UnsignedTinyInt


def _utc_now() -> datetime:
    return datetime.now(UTC)


class Upload(Base):
    __tablename__ = "uploads"
    __table_args__ = (
        Index("uk_uploads_object_key_visibility", "object_key", "visibility", unique=True, mysql_length={"object_key": 255}),
        Index("idx_uploads_user_status_created", "user_id", "status", desc("created_at")),
        {
            "mysql_engine": "InnoDB",
            "mysql_charset": "utf8mb4",
            "mysql_collate": "utf8mb4_0900_ai_ci",
            "mysql_auto_increment": str(AUTO_INCREMENT_START),
            "comment": "上传会话追踪表",
        },
    )

    upload_id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True, comment="上传记录ID，从10000开始")
    user_id: Mapped[int] = mapped_column(UnsignedBigInt, nullable=False, comment="上传者用户ID")
    visibility: Mapped[int] = mapped_column(
        UnsignedTinyInt,
        nullable=False,
        default=FileVisibility.PRIVATE,
        server_default="0",
        comment="可见性：0-private，1-public",
    )
    object_key: Mapped[str] = mapped_column(String(512), nullable=False, comment="完整对象存储Key")
    origin_name: Mapped[str] = mapped_column(String(255), nullable=False, comment="原始文件名")
    expected_size: Mapped[int] = mapped_column(
        UnsignedBigInt, nullable=False, default=0, server_default="0", comment="预期文件总大小(字节)"
    )
    content_type: Mapped[str] = mapped_column(
        String(128), nullable=False, default="", server_default="", comment="MIME类型"
    )
    upload_mode: Mapped[int] = mapped_column(
        UnsignedTinyInt,
        nullable=False,
        default=UploadMode.SINGLE,
        server_default="0",
        comment="上传模式：0-单文件PUT，1-分片Multipart",
    )
    provider_upload_id: Mapped[str] = mapped_column(
        String(255), nullable=False, default="", server_default="", comment="对象存储分片UploadId"
    )
    status: Mapped[int] = mapped_column(
        UnsignedTinyInt,
        nullable=False,
        default=UploadStatus.UPLOADING,
        server_default="0",
        comment="状态：0-uploading，1-completed，2-failed，3-expired",
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, comment="上传会话过期时间(UTC)")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, default=None, comment="上传完成时间(UTC)")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=_utc_now, server_default=func.now(), comment="创建时间(UTC)"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=_utc_now,
        onupdate=_utc_now,
        server_default=func.now(),
        comment="更新时间(UTC)",
    )
