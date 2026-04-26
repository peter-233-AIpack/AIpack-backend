from types import NoneType

from fastapi import APIRouter

from server.app.core.security import create_access_token, get_password_hash, verify_password
from server.app.models.user import UserCreate, UserLogin, User, Token, TokenData
from server.app.models.response import ResponseVo
from utils.misc.exceptions import AIPackException, StatusCode
from server.const import DB_STORAGE_HELPER_TYPE
from utils.db_storage.base_db_storage_helper import Gender
from utils.db_storage.db_storage_helper_provider import DbStorageHelperProvider
from utils.misc.settings import settings

router = APIRouter()


@router.post("/register", response_model=ResponseVo[NoneType])
async def register(user: UserCreate):
    if user.invite_code != settings.invite_code:
        raise AIPackException(StatusCode.ACCESS_DENIED)

    db_helper = DbStorageHelperProvider.get_helper(DB_STORAGE_HELPER_TYPE)
    db_user = db_helper.get_user_by_email(user.email)
    if db_user:
        raise AIPackException(StatusCode.EMAIL_ALREADY_REGISTERED)
    hashed_password = get_password_hash(user.password)
    user_obj = db_helper.create_user(user.username, user.email, hashed_password,
                                     user.gender.value if hasattr(user.gender, 'value') else Gender.UNKNOWN.value)
    return ResponseVo.success(None, "user registered successfully")


@router.post("/login", response_model=ResponseVo[Token])
async def login(form_data: UserLogin):
    db_helper = DbStorageHelperProvider.get_helper(DB_STORAGE_HELPER_TYPE)
    user = db_helper.get_user_by_email(form_data.email)
    if not user:
        raise AIPackException(StatusCode.EMAIL_NOT_REGISTERED)
    if not verify_password(form_data.password, user.password_hash):
        raise AIPackException(StatusCode.PASSWORD_INCORRECT)
    server_user = User(
        user_id=user.user_id,
        username=user.username,
        email=user.email,
        gender=user.gender,
        created_at=user.created_at,
        is_deleted=user.is_deleted,
        role=user.role
    )
    token_data = TokenData(user=server_user)
    access_token = create_access_token(data=token_data.model_dump())

    token = Token(access_token=access_token, token_type="bearer")
    return ResponseVo.success(token, message="Login successful")
