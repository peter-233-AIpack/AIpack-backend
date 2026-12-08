"""initial schema: users, uploads, files

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-06 00:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision: str = "0001_initial_schema"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

BigIntPK = sa.BigInteger().with_variant(mysql.BIGINT(unsigned=True), "mysql").with_variant(sa.Integer, "sqlite")
UnsignedBigInt = sa.BigInteger().with_variant(mysql.BIGINT(unsigned=True), "mysql")
UnsignedTinyInt = sa.SmallInteger().with_variant(mysql.TINYINT(unsigned=True), "mysql")


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("user_id", BigIntPK, autoincrement=True, nullable=False, comment="用户ID，从10000开始"),
        sa.Column("username", sa.String(length=100), nullable=False, comment="用户名"),
        sa.Column("email", sa.String(length=255), nullable=False, comment="用户邮箱（统一小写）"),
        sa.Column("gender", UnsignedTinyInt, server_default="0", nullable=False, comment="性别：0-未知，1-男，2-女"),
        sa.Column("password_hash", sa.String(length=255), nullable=False, comment="密码哈希"),
        sa.Column("role", UnsignedTinyInt, server_default="2", nullable=False, comment="角色：1-admin，2-client"),
        sa.Column("is_deleted", UnsignedTinyInt, server_default="0", nullable=False, comment="是否删除：0-否，1-是"),
        sa.Column(
            "delete_token",
            UnsignedBigInt,
            server_default="0",
            nullable=False,
            comment="唯一索引防冲突令牌：未删除为0，删除时置为user_id",
        ),
        sa.Column("deleted_at", sa.DateTime(), nullable=True, comment="软删除时间(UTC)"),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False, comment="注册时间(UTC)"),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False, comment="更新时间(UTC)"),
        sa.PrimaryKeyConstraint("user_id"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_0900_ai_ci",
        mysql_auto_increment="10000",
        comment="用户表",
    )
    op.create_index("uk_users_email_delete_token", "users", ["email", "delete_token"], unique=True)
    op.create_index("idx_users_deleted_created", "users", ["is_deleted", sa.desc(sa.column("created_at"))], unique=False)

    op.create_table(
        "uploads",
        sa.Column("upload_id", BigIntPK, autoincrement=True, nullable=False, comment="上传记录ID，从10000开始"),
        sa.Column("user_id", UnsignedBigInt, nullable=False, comment="上传者用户ID"),
        sa.Column("visibility", UnsignedTinyInt, server_default="0", nullable=False, comment="可见性：0-private，1-public"),
        sa.Column("object_key", sa.String(length=512), nullable=False, comment="完整对象存储Key"),
        sa.Column("origin_name", sa.String(length=255), nullable=False, comment="原始文件名"),
        sa.Column("expected_size", UnsignedBigInt, server_default="0", nullable=False, comment="预期文件总大小(字节)"),
        sa.Column("content_type", sa.String(length=128), server_default="", nullable=False, comment="MIME类型"),
        sa.Column("upload_mode", UnsignedTinyInt, server_default="0", nullable=False, comment="上传模式：0-单文件PUT，1-分片Multipart"),
        sa.Column("provider_upload_id", sa.String(length=255), server_default="", nullable=False, comment="对象存储分片UploadId"),
        sa.Column("status", UnsignedTinyInt, server_default="0", nullable=False, comment="状态：0-uploading，1-completed，2-failed，3-expired"),
        sa.Column("expires_at", sa.DateTime(), nullable=False, comment="上传会话过期时间(UTC)"),
        sa.Column("completed_at", sa.DateTime(), nullable=True, comment="上传完成时间(UTC)"),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False, comment="创建时间(UTC)"),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False, comment="更新时间(UTC)"),
        sa.PrimaryKeyConstraint("upload_id"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_0900_ai_ci",
        mysql_auto_increment="10000",
        comment="上传会话追踪表",
    )
    op.create_index(
        "uk_uploads_object_key_visibility",
        "uploads",
        ["object_key", "visibility"],
        unique=True,
        mysql_length={"object_key": 255},
    )
    op.create_index(
        "idx_uploads_user_status_created",
        "uploads",
        ["user_id", "status", sa.desc(sa.column("created_at"))],
        unique=False,
    )

    op.create_table(
        "files",
        sa.Column("file_id", BigIntPK, autoincrement=True, nullable=False, comment="文件ID，从10000开始"),
        sa.Column("user_id", UnsignedBigInt, nullable=False, comment="所属用户ID"),
        sa.Column("visibility", UnsignedTinyInt, server_default="0", nullable=False, comment="可见性：0-private，1-public"),
        sa.Column("file_name", sa.String(length=255), nullable=False, comment="原始文件名"),
        sa.Column("object_key", sa.String(length=512), nullable=False, comment="完整对象存储Key"),
        sa.Column("file_size", UnsignedBigInt, server_default="0", nullable=False, comment="实际文件大小(字节)"),
        sa.Column("content_type", sa.String(length=128), server_default="", nullable=False, comment="MIME类型"),
        sa.Column("is_deleted", UnsignedTinyInt, server_default="0", nullable=False, comment="是否软删除：0-否，1-是"),
        sa.Column("deleted_at", sa.DateTime(), nullable=True, comment="软删除时间(UTC)"),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False, comment="落库时间(UTC)"),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False, comment="更新时间(UTC)"),
        sa.PrimaryKeyConstraint("file_id"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_0900_ai_ci",
        mysql_auto_increment="10000",
        comment="正式文件元数据表",
    )
    op.create_index(
        "uk_files_object_key_visibility",
        "files",
        ["object_key", "visibility"],
        unique=True,
        mysql_length={"object_key": 255},
    )
    op.create_index(
        "idx_files_user_vis_del_created",
        "files",
        ["user_id", "visibility", "is_deleted", sa.desc(sa.column("created_at"))],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("idx_files_user_vis_del_created", table_name="files")
    op.drop_index("uk_files_object_key_visibility", table_name="files")
    op.drop_table("files")

    op.drop_index("idx_uploads_user_status_created", table_name="uploads")
    op.drop_index("uk_uploads_object_key_visibility", table_name="uploads")
    op.drop_table("uploads")

    op.drop_index("idx_users_deleted_created", table_name="users")
    op.drop_index("uk_users_email_delete_token", table_name="users")
    op.drop_table("users")
