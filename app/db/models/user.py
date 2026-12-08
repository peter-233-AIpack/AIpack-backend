from datetime import UTC, datetime

from sqlalchemy import DateTime, Index, String, desc, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.constants import AUTO_INCREMENT_START
from app.core.enums import UserGender, UserRole
from app.db.base import Base, BigIntPK, UnsignedBigInt, UnsignedTinyInt


def _utc_now() -> datetime:
    return datetime.now(UTC)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        Index("uk_users_email_delete_token", "email", "delete_token", unique=True),
        Index("idx_users_deleted_created", "is_deleted", desc("created_at")),
        {
            "mysql_engine": "InnoDB",
            "mysql_charset": "utf8mb4",
            "mysql_collate": "utf8mb4_0900_ai_ci",
            "mysql_auto_increment": str(AUTO_INCREMENT_START),
            "comment": "用户表",
        },
    )

    user_id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True, comment="用户ID，从10000开始")
    username: Mapped[str] = mapped_column(String(100), nullable=False, comment="用户名")
    email: Mapped[str] = mapped_column(String(255), nullable=False, comment="用户邮箱（统一小写）")
    gender: Mapped[int] = mapped_column(
        UnsignedTinyInt, nullable=False, default=UserGender.UNKNOWN, server_default="0", comment="性别：0-未知，1-男，2-女"
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False, comment="密码哈希")
    role: Mapped[int] = mapped_column(
        UnsignedTinyInt, nullable=False, default=UserRole.CLIENT, server_default="2", comment="角色：1-admin，2-client"
    )
    is_deleted: Mapped[int] = mapped_column(
        UnsignedTinyInt, nullable=False, default=0, server_default="0", comment="是否删除：0-否，1-是"
    )
    delete_token: Mapped[int] = mapped_column(
        UnsignedBigInt,
        nullable=False,
        default=0,
        server_default="0",
        comment="唯一索引防冲突令牌：未删除为0，删除时置为user_id",
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, default=None, comment="软删除时间(UTC)")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=_utc_now, server_default=func.now(), comment="注册时间(UTC)"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=_utc_now,
        onupdate=_utc_now,
        server_default=func.now(),
        comment="更新时间(UTC)",
    )
