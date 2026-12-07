from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums import UserGender, UserRole


class RegisterRequest(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=6, max_length=128)
    invite_code: str = Field(min_length=1, max_length=128)
    gender: UserGender = UserGender.UNKNOWN


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserInfoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    username: str
    email: str
    gender: UserGender
    role: UserRole
    created_at: datetime
