from datetime import date, time

from sqlalchemy import Boolean, Date, ForeignKey, Integer, String, Time
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.models.common import TimestampMixin, UUIDPrimaryKeyMixin


class Shift(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "shifts"

    organization_id: Mapped[str] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    start_time: Mapped[time] = mapped_column(Time(), nullable=False)
    end_time: Mapped[time] = mapped_column(Time(), nullable=False)
    grace_period_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    overtime_threshold_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    work_mode: Mapped[str | None] = mapped_column(String(32), nullable=True)


class ShiftAssignment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "shift_assignments"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    shift_id: Mapped[str] = mapped_column(ForeignKey("shifts.id"), nullable=False)
    effective_from: Mapped[date] = mapped_column(Date(), nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date(), nullable=True)


class AttendancePolicy(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "attendance_policies"

    organization_id: Mapped[str] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    standard_workday_minutes: Mapped[int] = mapped_column(Integer, default=480, nullable=False)
    full_day_minutes: Mapped[int] = mapped_column(Integer, default=480, nullable=False)
    half_day_minutes: Mapped[int] = mapped_column(Integer, default=240, nullable=False)
    late_grace_minutes: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    early_departure_grace_minutes: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    require_overtime_approval: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    allow_remote_clock_in: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    weekend_days_json: Mapped[str] = mapped_column(String(32), default="[5, 6]", nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
