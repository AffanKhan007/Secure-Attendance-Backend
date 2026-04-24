from typing import Annotated

from fastapi import APIRouter, Depends, Header

from app.api.deps import CurrentPrincipal, DatabaseSession, get_auth_service
from app.core.exceptions import AuthenticationError
from app.core.security import decode_token
from app.repositories.mfa_repo import MFARepository
from app.repositories.user_repo import UserRepository
from app.schemas.auth import TokenPairResponse
from app.schemas.common import MessageResponse
from app.schemas.mfa import (
    MFAConfirmRequest,
    MFADisableRequest,
    MFASetupResponse,
    MFAStatusResponse,
)
from app.services.auth_service import AuthService
from app.services.mfa_service import MFAService

router = APIRouter()


def _get_setup_user(db: DatabaseSession, mfa_token: str):
    claims = decode_token(mfa_token)
    if claims.get("typ") != "preauth" or claims.get("purpose") != "mfa_setup":
        raise AuthenticationError("Invalid MFA setup token")
    user = UserRepository(db).get(claims["sub"])
    if not user:
        raise AuthenticationError("User not found")
    return user


@router.post("/setup", response_model=MFASetupResponse)
def setup(mfa_token: Annotated[str, Header(alias="X-MFA-Token")], db: DatabaseSession):
    user = _get_setup_user(db, mfa_token)
    _, secret, uri = MFAService(MFARepository(db)).begin_setup(user)
    db.commit()
    return MFASetupResponse(secret=secret, otpauth_uri=uri)


@router.post("/confirm", response_model=TokenPairResponse)
def confirm(
    payload: MFAConfirmRequest,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
):
    return auth_service.complete_mfa_enrollment(
        mfa_token=payload.mfa_token,
        code=payload.code,
        ip_address=None,
        user_agent=None,
    )


@router.post("/disable", response_model=MessageResponse)
def disable(
    payload: MFADisableRequest,
    principal: CurrentPrincipal,
    db: DatabaseSession,
):
    MFAService(MFARepository(db)).disable(principal.user, payload.code)
    db.commit()
    return MessageResponse(message="MFA disabled")


@router.get("/status", response_model=MFAStatusResponse)
def status(principal: CurrentPrincipal, db: DatabaseSession):
    enabled, method_type = MFAService(MFARepository(db)).get_status(principal.user)
    return MFAStatusResponse(enabled=enabled, required=principal.user.require_mfa, method_type=method_type)
