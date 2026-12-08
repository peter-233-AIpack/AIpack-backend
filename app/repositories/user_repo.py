from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.enums import UserGender, UserRole
from app.db.models.user import User


class UserRepository:
    """Data access layer for the users table."""

    def create(
        self,
        session: Session,
        *,
        username: str,
        email: str,
        password_hash: str,
        gender: UserGender = UserGender.UNKNOWN,
        role: UserRole = UserRole.CLIENT,
    ) -> User:
        user = User(
            username=username,
            email=email,
            password_hash=password_hash,
            gender=int(gender),
            role=int(role),
            is_deleted=0,
            delete_token=0,
        )
        session.add(user)
        session.flush()
        return user

    def get_active_by_id(self, session: Session, user_id: int) -> User | None:
        stmt = select(User).where(
            User.user_id == user_id,
            User.is_deleted == 0,
        )
        return session.execute(stmt).scalar_one_or_none()

    def get_active_by_email(self, session: Session, email: str) -> User | None:
        # Uses uk_users_email_delete_token (email, delete_token)
        stmt = select(User).where(
            User.email == email,
            User.delete_token == 0,
        )
        return session.execute(stmt).scalar_one_or_none()

    def soft_delete(self, session: Session, user_id: int, deleted_at: datetime) -> bool:
        stmt = (
            update(User)
            .where(
                User.user_id == user_id,
                User.is_deleted == 0,
            )
            .values(
                is_deleted=1,
                delete_token=User.user_id,
                deleted_at=deleted_at,
            )
        )
        result = session.execute(stmt)
        return (result.rowcount or 0) > 0
