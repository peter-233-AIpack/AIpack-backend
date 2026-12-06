import hmac
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.enums import UserGender, UserRole
from app.core.exceptions import AIPackException, StatusCode
from app.core.security import create_access_token, hash_password, verify_password
from app.db.models.user import User
from app.repositories.user_repo import UserRepository


@dataclass(frozen=True, slots=True)
class LoginResult:
    access_token: str
    token_type: str
    user: User


class AuthService:
    """User registration, authentication, and account lifecycle use cases."""

    def __init__(self, settings: Settings, user_repo: UserRepository | None = None) -> None:
        self._settings = settings
        self._user_repo = user_repo or UserRepository()

    def register(
        self,
        session: Session,
        *,
        username: str,
        email: str,
        password: str,
        invite_code: str,
        gender: UserGender = UserGender.UNKNOWN,
    ) -> User:
        expected_code = self._settings.invite_code
        if not expected_code or not hmac.compare_digest(invite_code, expected_code):
            raise AIPackException(StatusCode.ACCESS_DENIED, message="Invalid invite code")

        normalized_email = email.strip().lower()
        existing = self._user_repo.get_active_by_email(session, normalized_email)
        if existing is not None:
            raise AIPackException(StatusCode.EMAIL_ALREADY_REGISTERED)

        password_hash = hash_password(password, self._settings.secrets.user_pw_secret_key)
        user = self._user_repo.create(
            session,
            username=username.strip(),
            email=normalized_email,
            password_hash=password_hash,
            gender=gender,
            role=UserRole.CLIENT,
        )
        session.commit()
        return user

    def login(self, session: Session, *, email: str, password: str) -> LoginResult:
        normalized_email = email.strip().lower()
        user = self._user_repo.get_active_by_email(session, normalized_email)
        if user is None:
            raise AIPackException(StatusCode.EMAIL_NOT_REGISTERED)

        if not verify_password(password, user.password_hash, self._settings.secrets.user_pw_secret_key):
            raise AIPackException(StatusCode.PASSWORD_INCORRECT)

        access_token = create_access_token(
            subject_user_id=user.user_id,
            role=user.role,
            jwt_secret_key=self._settings.secrets.jwt_secret_key,
        )
        return LoginResult(access_token=access_token, token_type="bearer", user=user)

    def get_active_user(self, session: Session, user_id: int) -> User:
        user = self._user_repo.get_active_by_id(session, user_id)
        if user is None:
            raise AIPackException(StatusCode.INVALID_TOKEN)
        return user

    def soft_delete_user(self, session: Session, user_id: int) -> None:
        deleted = self._user_repo.soft_delete(session, user_id, deleted_at=datetime.now(UTC))
        if not deleted:
            raise AIPackException(StatusCode.FAILURE, message="User not found")
        session.commit()
