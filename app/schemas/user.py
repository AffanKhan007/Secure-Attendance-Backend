from pydantic import Field

from app.schemas.common import InternalEmail, ORMModel, RequestModel


class UserCreateRequest(RequestModel):
    email: InternalEmail
    employee_code: str = Field(min_length=2, max_length=64)
    full_name: str = Field(min_length=2, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    organization_id: str
    manager_user_id: str | None = None
    require_mfa: bool = False


class UserUpdateRequest(RequestModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=255)
    manager_user_id: str | None = None
    require_mfa: bool | None = None
    is_active: bool | None = None


class UserRoleAssignmentRequest(RequestModel):
    role_codes: list[str]


class UserResponse(ORMModel):
    id: str
    email: str
    employee_code: str
    full_name: str
    organization_id: str
    manager_user_id: str | None
    is_active: bool
    require_mfa: bool
