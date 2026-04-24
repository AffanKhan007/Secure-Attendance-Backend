from datetime import date

from pydantic import Field

from app.schemas.common import ORMModel, RequestModel


class HolidayCreateRequest(RequestModel):
    organization_id: str
    holiday_date: date
    name: str = Field(min_length=2, max_length=255)
    is_paid: bool = True


class HolidayUpdateRequest(RequestModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    is_paid: bool | None = None


class HolidayResponse(ORMModel):
    id: str
    organization_id: str
    holiday_date: date
    name: str
    is_paid: bool
