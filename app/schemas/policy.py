from app.schemas.common import ORMModel, RequestModel


class AttendancePolicyCreateRequest(RequestModel):
    organization_id: str
    name: str
    description: str | None = None
    standard_workday_minutes: int = 480
    full_day_minutes: int = 480
    half_day_minutes: int = 240
    late_grace_minutes: int = 10
    early_departure_grace_minutes: int = 10
    require_overtime_approval: bool = True
    allow_remote_clock_in: bool = True
    weekend_days_json: str = "[5, 6]"
    is_default: bool = False


class AttendancePolicyUpdateRequest(RequestModel):
    name: str | None = None
    description: str | None = None
    standard_workday_minutes: int | None = None
    full_day_minutes: int | None = None
    half_day_minutes: int | None = None
    late_grace_minutes: int | None = None
    early_departure_grace_minutes: int | None = None
    require_overtime_approval: bool | None = None
    allow_remote_clock_in: bool | None = None
    weekend_days_json: str | None = None
    is_default: bool | None = None


class AttendancePolicyResponse(ORMModel):
    id: str
    organization_id: str
    name: str
    description: str | None
    standard_workday_minutes: int
    full_day_minutes: int
    half_day_minutes: int
    late_grace_minutes: int
    early_departure_grace_minutes: int
    require_overtime_approval: bool
    allow_remote_clock_in: bool
    weekend_days_json: str
    is_default: bool
