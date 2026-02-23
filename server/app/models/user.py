from pydantic import BaseModel
from typing import Optional
import datetime

class UserBase(BaseModel):
    username: str
    email: str
    gender: int = 0

class UserCreate(UserBase):
    password: str
    invite_code: str

class UserLogin(BaseModel):
    email: str
    password: str

class User(UserBase):
    user_id: int
    created_at: datetime.datetime
    is_deleted: int
    role: int

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    user: User