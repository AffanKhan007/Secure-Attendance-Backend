from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.models.common import TimestampMixin, UUIDPrimaryKeyMixin


class AttendanceEvent(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "attendance_events"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    session_id: Mapped[str | None] = mapped_column(ForeignKey("attendance_sessions.id"), nullable=True)
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    event_date: Mapped[date] = mapped_column(Date(), nullable=False)
    source: Mapped[str] = mapped_column(String(32), default="api", nullable=False)
    work_mode: Mapped[str | None] = mapped_column(String(32), nullable=True)
    metadata_json: Mapped[str | None] = mapped_column(String(2000), nullable=True)


class AttendanceSession(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "attendance_sessions"
    __table_args__ = (
        CheckConstraint("ended_at IS NULL OR ended_at >= started_at", name="valid_session_window"),
        Index(
            "uq_open_attendance_session_per_user",
            "user_id",
            unique=True,
            postgresql_where=text("ended_at IS NULL"),
        ),
    )

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    shift_id: Mapped[str | None] = mapped_column(ForeignKey("shifts.id"), nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    break_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    total_break_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="open", nullable=False)


class AttendanceDailySummary(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "attendance_daily_summaries"
    __table_args__ = (UniqueConstraint("user_id", "summary_date"),)

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    summary_date: Mapped[date] = mapped_column(Date(), nullable=False)
    first_clock_in_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_clock_out_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    worked_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    overtime_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="absent", nullable=False)
    is_payroll_locked: Mapped[bool] = mapped_column(default=False, nullable=False)
    policy_snapshot: Mapped[str | None] = mapped_column(String(4000), nullable=True)


class AttendanceCorrection(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "attendance_corrections"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    session_id: Mapped[str | None] = mapped_column(ForeignKey("attendance_sessions.id"), nullable=True)
    target_date: Mapped[date] = mapped_column(Date(), nullable=False)
    requested_start_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    requested_end_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reason: Mapped[str] = mapped_column(String(1000), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    reviewed_by_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    review_note: Mapped[str | None] = mapped_column(String(1000), nullable=True)


class OvertimeRequest(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "overtime_requests"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    summary_id: Mapped[str] = mapped_column(ForeignKey("attendance_daily_summaries.id"), nullable=False)
    reason: Mapped[str] = mapped_column(String(1000), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    requested_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    reviewed_by_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    review_note: Mapped[str | None] = mapped_column(String(1000), nullable=True)
