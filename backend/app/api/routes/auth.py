from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.api.deps.auth import bearer_scheme, get_current_user
from app.core.database import get_db
from app.core.errors import ServiceError
from app.models.auth import User
from app.schemas.auth import AuthUserResponse, CurrentUserResponse, LoginRequest, LoginResponse, LogoutResponse
from app.services.auth_service import AuthService


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> LoginResponse:
    return AuthService(db).login(payload)


@router.get("/me", response_model=CurrentUserResponse)
def me(user: User = Depends(get_current_user)) -> CurrentUserResponse:
    return CurrentUserResponse(user=AuthUserResponse.model_validate(user, from_attributes=True))


@router.post("/logout", response_model=LogoutResponse)
def logout(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> LogoutResponse:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise ServiceError(
            status_code=401,
            code="AUTH_REQUIRED",
            message="Authentication is required for this operation.",
        )
    AuthService(db).logout(credentials.credentials)
    return LogoutResponse(detail="Logged out successfully.")
