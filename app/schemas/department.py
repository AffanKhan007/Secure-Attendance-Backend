from pydantic import Field

from app.schemas.common import ORMModel, RequestModel


class DepartmentCreateRequest(RequestModel):
    organization_id: str
    name: str = Field(min_length=2, max_length=255)
    description: str | None = Field(default=None, max_length=500)


class DepartmentUpdateRequest(RequestModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    description: str | None = Field(default=None, max_length=500)


class DepartmentResponse(ORMModel):
    id: str
    organization_id: str
    name: str
    description: str | None
