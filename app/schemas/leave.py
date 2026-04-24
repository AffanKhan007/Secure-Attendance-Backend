from datetime import date, datetime

from pydantic import Field

from app.schemas.common import ORMModel, RequestModel


class LeaveRequestCreate(RequestModel):
    leave_type_id: str
    start_date: date
    end_date: date
    reason: str = Field(min_length=5, max_length=1000)


class LeaveReviewRequest(RequestModel):
    note: str | None = Field(default=None, max_length=1000)


class LeaveRequestResponse(ORMModel):
    id: str
    user_id: str
    leave_type_id: str
    start_date: date
    end_date: date
    reason: str
    status: str
    reviewed_by_user_id: str | None
    reviewed_at: datetime | None
    review_note: str | None
