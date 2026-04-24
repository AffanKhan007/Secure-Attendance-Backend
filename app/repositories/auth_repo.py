from __future__ import annotations

from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.db.models.session_token import LoginAttempt, PasswordResetToken, RefreshSession
from app.db.models.user import User


class AuthRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_user_by_email(self, email: str) -> User | None:
        return self.db.scalar(select(User).where(User.email == email))

    def add_login_attempt(self, attempt: LoginAttempt) -> None:
        self.db.add(attempt)
        self.db.flush()

    def add_refresh_session(self, session: RefreshSession) -> RefreshSession:
        self.db.add(session)
        self.db.flush()
        return session

    def get_refresh_session_by_hash(self, token_hash: str) -> RefreshSession | None:
        return self.db.scalar(select(RefreshSession).where(RefreshSession.token_hash == token_hash))

    def revoke_family(self, family_id: str, revoked_at: datetime, status: str) -> None:
        self.db.execute(
            update(RefreshSession)
            .where(RefreshSession.family_id == family_id, RefreshSession.status == "active")
            .values(status=status, revoked_at=revoked_at)
        )

    def get_active_sessions_for_user(self, user_id: str) -> list[RefreshSession]:
        stmt = select(RefreshSession).where(RefreshSession.user_id == user_id).order_by(RefreshSession.created_at.desc())
        return list(self.db.scalars(stmt).all())

    def get_refresh_session(self, session_id: str) -> RefreshSession | None:
        return self.db.get(RefreshSession, session_id)

    def add_password_reset_token(self, token: PasswordResetToken) -> PasswordResetToken:
        self.db.add(token)
        self.db.flush()
        return token

    def get_password_reset_token(self, token_hash: str) -> PasswordResetToken | None:
        return self.db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash))
