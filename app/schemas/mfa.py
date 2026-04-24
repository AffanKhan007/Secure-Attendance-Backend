from pydantic import BaseModel, Field

from app.schemas.common import RequestModel


class MFAVerifyRequest(RequestModel):
    mfa_token: str
    code: str = Field(min_length=6, max_length=8)


class MFASetupResponse(BaseModel):
    secret: str
    otpauth_uri: str


class MFAConfirmRequest(RequestModel):
    mfa_token: str
    code: str = Field(min_length=6, max_length=8)


class MFADisableRequest(RequestModel):
    code: str = Field(min_length=6, max_length=8)


class MFAStatusResponse(BaseModel):
    enabled: bool
    required: bool
    method_type: str | None = None
