from pydantic import Field

from app.schemas.common import ORMModel, RequestModel


class TeamCreateRequest(RequestModel):
    organization_id: str
    department_id: str | None = None
    name: str = Field(min_length=2, max_length=255)
    manager_user_id: str | None = None


class TeamUpdateRequest(RequestModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    manager_user_id: str | None = None


class TeamMemberAssignmentRequest(RequestModel):
    user_id: str


class TeamResponse(ORMModel):
    id: str
    organization_id: str
    department_id: str | None
    name: str
    manager_user_id: str | None
