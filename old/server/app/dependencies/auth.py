from fastapi import Header
from fastapi.params import Cookie
from jose import JWTError, jwt

from server.app.models.user import TokenData, User
from utils.misc.exceptions import AIPackException, StatusCode
from utils.misc.settings import settings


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
        payload = jwt.decode(token2, settings.auth.secrets.jwt_secret_key)
        token_data = TokenData(**payload)
    except JWTError:
        raise credentials_exception

    server_user = token_data.user

    if server_user is None:
        raise credentials_exception
    return server_user
