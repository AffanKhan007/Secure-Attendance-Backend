import re
from datetime import date, datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class RequestModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


def validate_internal_email(value: str) -> str:
    normalized = value.strip().lower()
    pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    if not re.fullmatch(pattern, normalized):
        raise ValueError("value is not a valid email address")
    return normalized


InternalEmail = Annotated[str, AfterValidator(validate_internal_email)]


class MessageResponse(BaseModel):
    message: str


class PaginationParams(BaseModel):
    limit: int = 50
    offset: int = 0


class DateRangeParams(BaseModel):
    start_date: date
    end_date: date


class TimestampedResponse(ORMModel):
    id: str
    created_at: datetime
    updated_at: datetime
