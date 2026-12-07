from fastapi import APIRouter

from app.api.deps import AuthServiceDep, CurrentUserDep, DbSessionDep
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserInfoResponse,
)
from app.schemas.common import ResponseVo

router = APIRouter()


@router.post("/register", response_model=ResponseVo[None])
def register(
    payload: RegisterRequest,
    session: DbSessionDep,
    auth_service: AuthServiceDep,
) -> ResponseVo[None]:
    auth_service.register(
        session,
        username=payload.username,
        email=payload.email,
        password=payload.password,
        invite_code=payload.invite_code,
        gender=payload.gender,
    )
    return ResponseVo.success(data=None, message="User registered successfully")


@router.post("/login", response_model=ResponseVo[TokenResponse])
def login(
    payload: LoginRequest,
    session: DbSessionDep,
    auth_service: AuthServiceDep,
) -> ResponseVo[TokenResponse]:
    result = auth_service.login(
        session,
        email=payload.email,
        password=payload.password,
    )
    return ResponseVo.success(
        data=TokenResponse(access_token=result.access_token, token_type=result.token_type),
        message="Login successful",
    )


@router.get("/me", response_model=ResponseVo[UserInfoResponse])
def get_me(
    current_user: CurrentUserDep,
    session: DbSessionDep,
    auth_service: AuthServiceDep,
) -> ResponseVo[UserInfoResponse]:
    user = auth_service.get_active_user(session, current_user.user_id)
    return ResponseVo.silent_success(data=UserInfoResponse.model_validate(user))
