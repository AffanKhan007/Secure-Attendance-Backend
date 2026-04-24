from datetime import date, datetime

from pydantic import BaseModel

from app.schemas.common import ORMModel, RequestModel


class AttendanceActionRequest(RequestModel):
    occurred_at: datetime | None = None
    work_mode: str | None = None


class AttendanceSessionResponse(ORMModel):
    id: str
    user_id: str
    shift_id: str | None
    started_at: datetime
    ended_at: datetime | None
    break_started_at: datetime | None
    total_break_seconds: int
    status: str


class AttendanceSummaryResponse(ORMModel):
    id: str
    user_id: str
    summary_date: date
    first_clock_in_at: datetime | None
    last_clock_out_at: datetime | None
    worked_seconds: int
    overtime_seconds: int
    status: str
    is_payroll_locked: bool


class AttendanceHistoryResponse(BaseModel):
    sessions: list[AttendanceSessionResponse]
    summaries: list[AttendanceSummaryResponse]


class TeamAttendanceItem(BaseModel):
    user_id: str
    full_name: str
    summary_date: date
    status: str
    worked_seconds: int
