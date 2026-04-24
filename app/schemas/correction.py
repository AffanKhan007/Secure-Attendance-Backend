from datetime import date, datetime

from pydantic import Field

from app.schemas.common import ORMModel, RequestModel


class CorrectionCreateRequest(RequestModel):
    session_id: str | None = None
    target_date: date
    requested_start_at: datetime | None = None
    requested_end_at: datetime | None = None
    reason: str = Field(min_length=5, max_length=1000)


class CorrectionReviewRequest(RequestModel):
    note: str | None = Field(default=None, max_length=1000)


class CorrectionResponse(ORMModel):
    id: str
    user_id: str
    session_id: str | None
    target_date: date
    requested_start_at: datetime | None
    requested_end_at: datetime | None
    reason: str
    status: str
    reviewed_by_user_id: str | None
    reviewed_at: datetime | None
    review_note: str | None
