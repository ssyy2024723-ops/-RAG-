from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import ServiceError
from app.models.auth import AuthSession, User
from app.repositories.auth_repository import AuthRepository
from app.schemas.auth import AuthUserResponse, LoginRequest, LoginResponse


def hash_password(password: str, salt: bytes | None = None) -> str:
    iterations = 390000
    salt_bytes = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_bytes, iterations)
    return f"pbkdf2_sha256${iterations}${salt_bytes.hex()}${digest.hex()}"


def verify_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, iterations_raw, salt_hex, digest_hex = password_hash.split("$", 3)
    except ValueError:
        return False
    if algorithm != "pbkdf2_sha256":
        return False
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt_hex),
        int(iterations_raw),
    )
    return hmac.compare_digest(digest.hex(), digest_hex)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class AuthService:
    def __init__(self, db: Session) -> None:
        self.repository = AuthRepository(db)
        self.settings = get_settings()

    def ensure_default_users(self) -> None:
        self.repository.delete_expired_sessions(datetime.now(timezone.utc))
        self._upsert_seed_user(
            username=self.settings.auth_admin_username,
            password=self.settings.auth_admin_password,
            role="admin",
        )
        self._upsert_seed_user(
            username=self.settings.auth_member_username,
            password=self.settings.auth_member_password,
            role="member",
        )

    def login(self, payload: LoginRequest) -> LoginResponse:
        user = self.repository.get_user_by_username(payload.username.strip())
        if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
            raise ServiceError(
                status_code=401,
                code="AUTH_INVALID_CREDENTIALS",
                message="Invalid username or password.",
            )

        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(hours=self.settings.auth_token_ttl_hours)
        raw_token = secrets.token_urlsafe(32)
        session = self.repository.save_session(
            AuthSession(
                id=f"sess-{uuid4().hex[:12]}",
                user_id=user.id,
                token_hash=hash_token(raw_token),
                expires_at=expires_at,
                last_used_at=now,
            )
        )
        return LoginResponse(
            access_token=raw_token,
            expires_at=session.expires_at,
            user=AuthUserResponse.model_validate(user, from_attributes=True),
        )

    def authenticate_token(self, token: str, *, touch: bool = True) -> User:
        session = self.repository.get_session_by_token_hash(hash_token(token))
        now = datetime.now(timezone.utc)
        if not session:
            raise ServiceError(
                status_code=401,
                code="AUTH_REQUIRED",
                message="Authentication is required for this operation.",
            )
        expires_at = self._coerce_utc(session.expires_at)
        if expires_at <= now:
            self.repository.delete_session(session)
            raise ServiceError(
                status_code=401,
                code="AUTH_SESSION_EXPIRED",
                message="The login session has expired. Please sign in again.",
            )

        user = session.user
        if user is None or not user.is_active:
            self.repository.delete_session(session)
            raise ServiceError(
                status_code=401,
                code="AUTH_ACCOUNT_INACTIVE",
                message="This account is not available.",
            )

        if touch:
            session.last_used_at = now
            self.repository.commit()
        return user

    def logout(self, token: str) -> None:
        self.repository.delete_session_by_token_hash(hash_token(token))

    def _upsert_seed_user(self, *, username: str, password: str, role: str) -> None:
        normalized = username.strip()
        existing = self.repository.get_user_by_username(normalized)
        password_hash = hash_password(password)
        if existing:
            existing.password_hash = password_hash
            existing.role = role
            existing.is_active = True
            self.repository.save_user(existing)
            return

        self.repository.save_user(
            User(
                id=f"user-{uuid4().hex[:12]}",
                username=normalized,
                password_hash=password_hash,
                role=role,
                is_active=True,
            )
        )

    def _coerce_utc(self, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
