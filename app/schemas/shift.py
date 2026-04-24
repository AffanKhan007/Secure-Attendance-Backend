from datetime import date, time

from pydantic import Field

from app.schemas.common import ORMModel, RequestModel


class ShiftCreateRequest(RequestModel):
    organization_id: str
    name: str = Field(min_length=2, max_length=255)
    start_time: time
    end_time: time
    grace_period_minutes: int = Field(default=0, ge=0, le=180)
    overtime_threshold_minutes: int = Field(default=0, ge=0, le=720)
    work_mode: str | None = None


class ShiftUpdateRequest(RequestModel):
    name: str | None = None
    start_time: time | None = None
    end_time: time | None = None
    grace_period_minutes: int | None = Field(default=None, ge=0, le=180)
    overtime_threshold_minutes: int | None = Field(default=None, ge=0, le=720)
    work_mode: str | None = None


class ShiftAssignmentRequest(RequestModel):
    user_id: str
    shift_id: str
    effective_from: date
    effective_to: date | None = None


class ShiftResponse(ORMModel):
    id: str
    organization_id: str
    name: str
    start_time: time
    end_time: time
    grace_period_minutes: int
    overtime_threshold_minutes: int
    work_mode: str | None
