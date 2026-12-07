from collections.abc import Generator
from dataclasses import dataclass
from typing import Annotated

from fastapi import Cookie, Depends, Header, Request
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.enums import UserRole
from app.core.exceptions import AIPackException, StatusCode
from app.core.security import decode_access_token
from app.db.session import get_db_session
from app.services.auth_service import AuthService
from app.services.file_service import FileService
from app.services.upload_service import UploadService
from app.storage.factory import get_object_storage
from app.storage.interface import BaseObjectStorage


@dataclass(frozen=True, slots=True)
class CurrentUser:
    user_id: int
    role: UserRole


def get_app_settings() -> Settings:
    return get_settings()


def get_db() -> Generator[Session, None, None]:
    yield from get_db_session()


def get_storage() -> BaseObjectStorage:
    return get_object_storage()


SettingsDep = Annotated[Settings, Depends(get_app_settings)]
DbSessionDep = Annotated[Session, Depends(get_db)]
StorageDep = Annotated[BaseObjectStorage, Depends(get_storage)]


def get_auth_service(settings: SettingsDep) -> AuthService:
    return AuthService(settings=settings)


def get_upload_service(settings: SettingsDep, storage: StorageDep) -> UploadService:
    return UploadService(settings=settings, storage=storage)


def get_file_service(settings: SettingsDep, storage: StorageDep) -> FileService:
    return FileService(settings=settings, storage=storage)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
UploadServiceDep = Annotated[UploadService, Depends(get_upload_service)]
FileServiceDep = Annotated[FileService, Depends(get_file_service)]


def get_current_user(
    request: Request,
    settings: SettingsDep,
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
    authorization_cookie: Annotated[str | None, Cookie(alias="Authorization")] = None,
) -> CurrentUser:
    raw_token = authorization or authorization_cookie
    if not raw_token or not raw_token.startswith("Bearer "):
        raise AIPackException(StatusCode.INVALID_TOKEN)

    token = raw_token.removeprefix("Bearer ").strip()
    if not token:
        raise AIPackException(StatusCode.INVALID_TOKEN)

    payload = decode_access_token(token, settings.secrets.jwt_secret_key)
    try:
        user_id = int(payload["sub"])
        role = UserRole(int(payload["role"]))
    except (TypeError, ValueError) as exc:
        raise AIPackException(StatusCode.INVALID_TOKEN) from exc

    request.state.user_id = user_id
    return CurrentUser(user_id=user_id, role=role)


CurrentUserDep = Annotated[CurrentUser, Depends(get_current_user)]


def require_admin(current_user: CurrentUserDep) -> CurrentUser:
    if current_user.role != UserRole.ADMIN:
        raise AIPackException(StatusCode.ACCESS_DENIED)
    return current_user


AdminUserDep = Annotated[CurrentUser, Depends(require_admin)]
