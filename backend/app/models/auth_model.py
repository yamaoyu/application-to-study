import os
from datetime import datetime

from pydantic import BaseModel

from app.models.admin_model import UserRole, UserStatus

ENV = os.getenv("ENV", "DEV")


class LoginUserInfo(BaseModel):
    username: str
    password: str


class LoginUserResponse(BaseModel):
    access_token: str
    token_type: str
    role: UserRole
    must_change_password: bool


class LoginResult(LoginUserResponse):
    refresh_token: str
    device_id: str
    expires_at: datetime


class RefreshTokenInfo(BaseModel):
    refresh_token: str
    device_id: str
    expires_at: datetime


class regenerateAccessTokenResponse(LoginUserResponse):
    pass


class AuthenticatedUser(BaseModel):
    username: str
    role: UserRole
    status: UserStatus
    token_version: int
