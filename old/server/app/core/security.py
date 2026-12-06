import datetime as dt
import hashlib
import hmac
from datetime import datetime, timedelta

from fastapi.encoders import jsonable_encoder
from jose import jwt

from utils.misc.const import HOUR_SEC
from utils.misc.settings import settings


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return hashed_password == get_password_hash(plain_password)

def get_password_hash(password: str) -> str:
    return hmac.new(settings.auth.secrets.user_pw_secret_key.encode(), password.encode(), hashlib.md5).hexdigest()

def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(dt.UTC) + expires_delta
    else:
        expire = datetime.now(dt.UTC) + timedelta(seconds=3 * HOUR_SEC)
    expire = expire.timestamp()
    to_encode.update({"exp": expire})
    to_encode = jsonable_encoder(to_encode)
    encoded_jwt = jwt.encode(to_encode, settings.auth.secrets.jwt_secret_key)
    return encoded_jwt
