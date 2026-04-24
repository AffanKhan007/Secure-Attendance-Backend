from datetime import datetime

from pydantic import Field

from app.schemas.common import ORMModel, RequestModel


class OvertimeRequestCreate(RequestModel):
    summary_id: str
    requested_minutes: int = Field(ge=1, le=720)
    reason: str = Field(min_length=5, max_length=1000)


class OvertimeReviewRequest(RequestModel):
    note: str | None = Field(default=None, max_length=1000)


class OvertimeRequestResponse(ORMModel):
    id: str
    user_id: str
    summary_id: str
    requested_minutes: int
    reason: str
    status: str
    reviewed_by_user_id: str | None
    reviewed_at: datetime | None
    review_note: str | None
