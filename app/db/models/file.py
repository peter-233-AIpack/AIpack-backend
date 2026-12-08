from datetime import UTC, datetime

from sqlalchemy import DateTime, Index, String, desc, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.constants import AUTO_INCREMENT_START
from app.core.enums import FileVisibility
from app.db.base import Base, BigIntPK, UnsignedBigInt, UnsignedTinyInt


def _utc_now() -> datetime:
    return datetime.now(UTC)


class File(Base):
    __tablename__ = "files"
    __table_args__ = (
        Index("uk_files_object_key_visibility", "object_key", "visibility", unique=True, mysql_length={"object_key": 255}),
        Index("idx_files_user_vis_del_created", "user_id", "visibility", "is_deleted", desc("created_at")),
        {
            "mysql_engine": "InnoDB",
            "mysql_charset": "utf8mb4",
            "mysql_collate": "utf8mb4_0900_ai_ci",
            "mysql_auto_increment": str(AUTO_INCREMENT_START),
            "comment": "正式文件元数据表",
        },
    )

    file_id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True, comment="文件ID，从10000开始")
    user_id: Mapped[int] = mapped_column(UnsignedBigInt, nullable=False, comment="所属用户ID")
    visibility: Mapped[int] = mapped_column(
        UnsignedTinyInt,
        nullable=False,
        default=FileVisibility.PRIVATE,
        server_default="0",
        comment="可见性：0-private，1-public",
    )
    file_name: Mapped[str] = mapped_column(String(255), nullable=False, comment="原始文件名")
    object_key: Mapped[str] = mapped_column(String(512), nullable=False, comment="完整对象存储Key")
    file_size: Mapped[int] = mapped_column(
        UnsignedBigInt, nullable=False, default=0, server_default="0", comment="实际文件大小(字节)"
    )
    content_type: Mapped[str] = mapped_column(
        String(128), nullable=False, default="", server_default="", comment="MIME类型"
    )
    is_deleted: Mapped[int] = mapped_column(
        UnsignedTinyInt, nullable=False, default=0, server_default="0", comment="是否软删除：0-否，1-是"
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, default=None, comment="软删除时间(UTC)")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=_utc_now, server_default=func.now(), comment="落库时间(UTC)"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=_utc_now,
        onupdate=_utc_now,
        server_default=func.now(),
        comment="更新时间(UTC)",
    )
