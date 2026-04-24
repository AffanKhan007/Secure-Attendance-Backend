from abc import ABC, abstractmethod

from app.core.exceptions import AuthenticationError
from app.core.security import verify_password
from app.db.models.user import User
from app.repositories.auth_repo import AuthRepository
from app.repositories.identity_repo import IdentityProviderRepository


class IdentityProvider(ABC):
    @abstractmethod
    def authenticate(self, *, username: str, password: str) -> User:
        raise NotImplementedError


class LocalIdentityProvider(IdentityProvider):
    def __init__(self, auth_repo: AuthRepository):
        self.auth_repo = auth_repo

    def authenticate(self, *, username: str, password: str) -> User:
        user = self.auth_repo.get_user_by_email(username)
        if not user or not user.password_hash or not verify_password(password, user.password_hash):
            raise AuthenticationError("Invalid credentials")
        if not user.is_active or user.deactivated_at is not None:
            raise AuthenticationError("Account is inactive")
        return user


class IdentityProviderService:
    def __init__(self, identity_repo: IdentityProviderRepository, auth_repo: AuthRepository):
        self.identity_repo = identity_repo
        self.auth_repo = auth_repo

    def list_providers(self):
        return self.identity_repo.list_providers()

    def local_provider(self) -> IdentityProvider:
        provider = self.identity_repo.get_provider_by_name("local")
        if not provider or not provider.is_enabled:
            raise AuthenticationError("Local authentication is unavailable")
        return LocalIdentityProvider(self.auth_repo)

    def provider_placeholder(self, provider_name: str, action: str) -> dict[str, str]:
        provider = self.identity_repo.get_provider_by_name(provider_name)
        if not provider:
            raise AuthenticationError("Authentication provider is unavailable")
        return {
            "provider": provider_name,
            "status": "not_implemented",
            "message": f"{provider_name.upper()} {action} is planned but not enabled in this deployment",
        }
