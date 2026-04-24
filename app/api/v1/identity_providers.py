from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_auth_service
from app.schemas.auth import AuthProviderActionResponse
from app.schemas.identity_provider import IdentityProviderResponse
from app.services.auth_service import AuthService

router = APIRouter()


@router.get("", response_model=list[IdentityProviderResponse])
def list_providers(auth_service: Annotated[AuthService, Depends(get_auth_service)]):
    return auth_service.identity_provider_service.list_providers()


@router.get("/oidc/start", response_model=AuthProviderActionResponse)
def oidc_start(auth_service: Annotated[AuthService, Depends(get_auth_service)]):
    return auth_service.identity_provider_service.provider_placeholder("oidc", "login start")


@router.get("/oidc/callback", response_model=AuthProviderActionResponse)
def oidc_callback(auth_service: Annotated[AuthService, Depends(get_auth_service)]):
    return auth_service.identity_provider_service.provider_placeholder("oidc", "callback")


@router.get("/saml/start", response_model=AuthProviderActionResponse)
def saml_start(auth_service: Annotated[AuthService, Depends(get_auth_service)]):
    return auth_service.identity_provider_service.provider_placeholder("saml", "login start")


@router.post("/saml/callback", response_model=AuthProviderActionResponse)
def saml_callback(auth_service: Annotated[AuthService, Depends(get_auth_service)]):
    return auth_service.identity_provider_service.provider_placeholder("saml", "callback")
