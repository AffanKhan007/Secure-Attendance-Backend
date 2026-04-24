from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.user_mfa import MFAChallenge, UserMFAMethod


class MFARepository:
    def __init__(self, db: Session):
        self.db = db

    def get_active_method(self, user_id: str) -> UserMFAMethod | None:
        stmt = select(UserMFAMethod).where(
            UserMFAMethod.user_id == user_id,
            UserMFAMethod.disabled_at.is_(None),
            UserMFAMethod.is_verified.is_(True),
        )
        return self.db.scalar(stmt)

    def get_any_method(self, user_id: str) -> UserMFAMethod | None:
        return self.db.scalar(select(UserMFAMethod).where(UserMFAMethod.user_id == user_id))

    def add_method(self, method: UserMFAMethod) -> UserMFAMethod:
        self.db.add(method)
        self.db.flush()
        return method

    def add_challenge(self, challenge: MFAChallenge) -> MFAChallenge:
        self.db.add(challenge)
        self.db.flush()
        return challenge

    def get_challenge(self, challenge_id: str) -> MFAChallenge | None:
        return self.db.get(MFAChallenge, challenge_id)
