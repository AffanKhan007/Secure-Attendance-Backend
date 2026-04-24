from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import InternalEmail, ORMModel, RequestModel


class LoginRequest(RequestModel):
    email: InternalEmail
    password: str = Field(min_length=8, max_length=128)


class RefreshRequest(RequestModel):
    refresh_token: str


class ChangePasswordRequest(RequestModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


class ForgotPasswordRequest(RequestModel):
    email: InternalEmail


class ResetPasswordRequest(RequestModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)


class TokenPairResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class LoginResponse(BaseModel):
    status: str
    access_token: str | None = None
    refresh_token: str | None = None
    token_type: str | None = None
    expires_in: int | None = None
    mfa_token: str | None = None
    mfa_enrollment_required: bool = False


class CurrentSessionResponse(BaseModel):
    id: str
    status: str
    created_at: datetime
    expires_at: datetime
    user_agent: str | None = None
    ip_address: str | None = None


class CurrentUserResponse(ORMModel):
    id: str
    email: str
    employee_code: str
    full_name: str
    is_active: bool
    require_mfa: bool
    permissions: list[str]


class AuthProviderActionResponse(BaseModel):
    provider: str
    status: str
    message: str
