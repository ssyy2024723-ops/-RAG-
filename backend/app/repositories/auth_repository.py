from __future__ import annotations

from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, joinedload

from app.models.auth import AuthSession, User


class AuthRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_user_by_username(self, username: str) -> User | None:
        statement = select(User).where(User.username == username)
        return self.db.scalar(statement)

    def get_user_by_id(self, user_id: str) -> User | None:
        statement = select(User).where(User.id == user_id)
        return self.db.scalar(statement)

    def delete_non_admin_users(self, admin_username: str) -> None:
        statement = select(User).where(
            (User.username != admin_username) | (User.role != "admin")
        )
        for user in self.db.scalars(statement):
            self.db.delete(user)
        self.db.commit()

    def save_user(self, user: User) -> User:
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def save_session(self, session: AuthSession) -> AuthSession:
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def get_session_by_token_hash(self, token_hash: str) -> AuthSession | None:
        statement = (
            select(AuthSession)
            .options(joinedload(AuthSession.user))
            .where(AuthSession.token_hash == token_hash)
        )
        return self.db.scalar(statement)

    def delete_session(self, session: AuthSession) -> None:
        self.db.delete(session)
        self.db.commit()

    def delete_session_by_token_hash(self, token_hash: str) -> None:
        self.db.execute(delete(AuthSession).where(AuthSession.token_hash == token_hash))
        self.db.commit()

    def delete_expired_sessions(self, now: datetime) -> None:
        self.db.execute(delete(AuthSession).where(AuthSession.expires_at <= now))
        self.db.commit()

    def commit(self) -> None:
        self.db.commit()
