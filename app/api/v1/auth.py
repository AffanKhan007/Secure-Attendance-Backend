from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.api.deps import CurrentPrincipal, get_auth_service, get_request_ip, get_request_user_agent
from app.core.config import settings
from app.core.rate_limit import RateLimiter
from app.db.session import get_redis
from app.schemas.auth import (
    ChangePasswordRequest,
    CurrentSessionResponse,
    CurrentUserResponse,
    ForgotPasswordRequest,
    LoginRequest,
    LoginResponse,
    RefreshRequest,
    ResetPasswordRequest,
    TokenPairResponse,
)
from app.schemas.common import MessageResponse
from app.schemas.mfa import MFAVerifyRequest
from app.services.auth_service import AuthService

router = APIRouter()


def _rate_limit(key: str, limit: int) -> None:
    RateLimiter(get_redis()).hit(key, limit, settings.rate_limit_window_seconds)


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, request: Request, auth_service: Annotated[AuthService, Depends(get_auth_service)]):
    _rate_limit(f"login:{get_request_ip(request)}:{payload.email}", settings.rate_limit_login)
    return auth_service.login(
        email=payload.email,
        password=payload.password,
        ip_address=get_request_ip(request),
        user_agent=get_request_user_agent(request),
    )


@router.post("/mfa/verify", response_model=TokenPairResponse)
def verify_mfa(
    payload: MFAVerifyRequest,
    request: Request,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
):
    _rate_limit(f"mfa:{get_request_ip(request)}", settings.rate_limit_mfa)
    return auth_service.verify_mfa(
        mfa_token=payload.mfa_token,
        code=payload.code,
        ip_address=get_request_ip(request),
        user_agent=get_request_user_agent(request),
    )


@router.post("/refresh", response_model=TokenPairResponse)
def refresh(
    payload: RefreshRequest,
    request: Request,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
):
    _rate_limit(f"refresh:{get_request_ip(request)}", settings.rate_limit_refresh)
    return auth_service.refresh(
        refresh_token=payload.refresh_token,
        ip_address=get_request_ip(request),
        user_agent=get_request_user_agent(request),
    )


@router.post("/logout", response_model=MessageResponse)
def logout(principal: CurrentPrincipal, auth_service: Annotated[AuthService, Depends(get_auth_service)]):
    if not principal.session_id:
        return MessageResponse(message="No active session found")
    auth_service.logout(principal, principal.session_id)
    return MessageResponse(message="Logged out")


@router.post("/logout-all", response_model=MessageResponse)
def logout_all(principal: CurrentPrincipal, auth_service: Annotated[AuthService, Depends(get_auth_service)]):
    auth_service.logout_all(principal)
    return MessageResponse(message="All sessions revoked")


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    payload: ChangePasswordRequest,
    principal: CurrentPrincipal,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
):
    auth_service.change_password(principal, payload.current_password, payload.new_password)
    return MessageResponse(message="Password changed")


@router.post("/forgot-password", response_model=MessageResponse)
def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
):
    _rate_limit(
        f"forgot-password:{get_request_ip(request)}:{payload.email}",
        settings.rate_limit_password_reset,
    )
    auth_service.request_password_reset(email=payload.email, ip_address=get_request_ip(request))
    return MessageResponse(message="If the account exists, reset instructions have been issued")


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(
    payload: ResetPasswordRequest,
    request: Request,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
):
    _rate_limit(
        f"reset-password:{get_request_ip(request)}",
        settings.rate_limit_password_reset,
    )
    auth_service.reset_password(
        token=payload.token,
        new_password=payload.new_password,
        ip_address=get_request_ip(request),
    )
    return MessageResponse(message="Password reset completed")


@router.get("/me", response_model=CurrentUserResponse)
def me(principal: CurrentPrincipal, auth_service: Annotated[AuthService, Depends(get_auth_service)]):
    return auth_service.get_me(principal)


@router.get("/sessions", response_model=list[CurrentSessionResponse])
def sessions(principal: CurrentPrincipal, auth_service: Annotated[AuthService, Depends(get_auth_service)]):
    return auth_service.get_sessions(principal)
