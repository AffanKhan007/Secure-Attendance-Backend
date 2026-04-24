from app.schemas.common import ORMModel


class IdentityProviderResponse(ORMModel):
    id: str
    name: str
    provider_type: str
    is_enabled: bool
