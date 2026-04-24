from collections.abc import Iterable

from app.core.exceptions import AuthorizationError


def require_permissions(user_permissions: Iterable[str], required: set[str]) -> None:
    available = set(user_permissions)
    if not required.issubset(available):
        raise AuthorizationError("Missing required permission")


def require_self_or_permission(*, actor_id: str, subject_id: str, permissions: Iterable[str], allowed: str) -> None:
    if actor_id == subject_id:
        return
    require_permissions(permissions, {allowed})
