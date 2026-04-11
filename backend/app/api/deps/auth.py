from __future__ import annotations

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import ServiceError
from app.models.auth import User
from app.services.auth_service import AuthService


bearer_scheme = HTTPBearer(auto_error=False)


def get_optional_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    if credentials is None:
        return None
    if credentials.scheme.lower() != "bearer":
        raise ServiceError(
            status_code=401,
            code="AUTH_INVALID_SCHEME",
            message="Only Bearer authentication is supported.",
        )
    return AuthService(db).authenticate_token(credentials.credentials)


def get_current_user(user: User | None = Depends(get_optional_current_user)) -> User:
    if user is None:
        raise ServiceError(
            status_code=401,
            code="AUTH_REQUIRED",
            message="Authentication is required for this operation.",
        )
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise ServiceError(
            status_code=403,
            code="AUTH_FORBIDDEN",
            message="Administrator privileges are required for this operation.",
        )
    return user
