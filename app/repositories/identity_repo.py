from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.auth_provider import AuthProvider


class IdentityProviderRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_providers(self) -> list[AuthProvider]:
        return list(self.db.scalars(select(AuthProvider).order_by(AuthProvider.name)).all())

    def get_provider_by_name(self, name: str) -> AuthProvider | None:
        return self.db.scalar(select(AuthProvider).where(AuthProvider.name == name))
