from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AuthUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str
    role: str


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: datetime
    user: AuthUserResponse


class CurrentUserResponse(BaseModel):
    user: AuthUserResponse


class LogoutResponse(BaseModel):
    detail: str
