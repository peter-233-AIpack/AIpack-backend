from fastapi import Header
from fastapi.params import Cookie
from jose import jwt, JWTError

from server.app.models.response import AIPackException, StatusCode
from server.app.models.user import User, TokenData
from server.app.core.config import settings


def get_current_user(
        token: str = Header(alias="Authorization", default=None),
        token_backup: str = Cookie(alias="Authorization", default=None),
) -> User:
    credentials_exception = AIPackException(StatusCode.INVALID_TOKEN)

    if token is None:
        token = token_backup
    if token is None:
        raise credentials_exception

    try:
        if not token.startswith("Bearer "):
            raise credentials_exception

        token2 = token.replace("Bearer ", "")
        print(token2)
        payload = jwt.decode(token2, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
        print(payload)
        token_data = TokenData(**payload)
    except JWTError as e:
        print(e)
        raise credentials_exception

    server_user = token_data.user

    if server_user is None:
        raise credentials_exception
    return server_user
