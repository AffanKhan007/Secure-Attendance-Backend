from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.models.common import TimestampMixin, UUIDPrimaryKeyMixin


class UserMFAMethod(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "user_mfa_methods"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    method_type: Mapped[str] = mapped_column(String(32), nullable=False)
    secret_encrypted: Mapped[str] = mapped_column(String(255), nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    disabled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class MFAChallenge(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "mfa_challenges"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    method_id: Mapped[str | None] = mapped_column(ForeignKey("user_mfa_methods.id"), nullable=True)
    challenge_type: Mapped[str] = mapped_column(String(32), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    satisfied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    failed_attempts: Mapped[int] = mapped_column(default=0, nullable=False)
