import hashlib
import hmac
from datetime import UTC, datetime, timedelta
from typing import Any

from jose import JWTError, jwt

from app.core.constants import DEFAULT_JWT_EXPIRE_SECONDS, JWT_ALGORITHM
from app.core.exceptions import AIPackException, StatusCode


def hash_password(plain_password: str, secret_key: str) -> str:
    return hmac.new(
        secret_key.encode("utf-8"),
        plain_password.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def verify_password(plain_password: str, hashed_password: str, secret_key: str) -> bool:
    expected = hash_password(plain_password, secret_key)
    return hmac.compare_digest(expected, hashed_password)


def create_access_token(
    subject_user_id: int,
    role: int,
    jwt_secret_key: str,
    expires_delta: timedelta | None = None,
) -> str:
    now = datetime.now(UTC)
    expire = now + (expires_delta or timedelta(seconds=DEFAULT_JWT_EXPIRE_SECONDS))
    payload: dict[str, Any] = {
        "sub": str(subject_user_id),
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(payload, jwt_secret_key, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str, jwt_secret_key: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(token, jwt_secret_key, algorithms=[JWT_ALGORITHM])
    except JWTError as exc:
        raise AIPackException(StatusCode.INVALID_TOKEN) from exc
    if "sub" not in payload or "role" not in payload:
        raise AIPackException(StatusCode.INVALID_TOKEN)
    return payload
