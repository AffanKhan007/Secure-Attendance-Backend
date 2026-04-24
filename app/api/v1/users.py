
from fastapi import APIRouter

from app.api.deps import CurrentPrincipal, DatabaseSession
from app.schemas.user import (
    UserCreateRequest,
    UserResponse,
    UserRoleAssignmentRequest,
    UserUpdateRequest,
)
from app.services.user_service import UserService

router = APIRouter()


@router.post("", response_model=UserResponse)
def create_user(payload: UserCreateRequest, principal: CurrentPrincipal, db: DatabaseSession):
    return UserService(db).create_user(principal, payload)


@router.get("/{user_id}", response_model=UserResponse)
def get_user(user_id: str, principal: CurrentPrincipal, db: DatabaseSession):
    return UserService(db).get_user(principal, user_id)


@router.patch("/{user_id}", response_model=UserResponse)
def update_user(user_id: str, payload: UserUpdateRequest, principal: CurrentPrincipal, db: DatabaseSession):
    return UserService(db).update_user(principal, user_id, payload)


@router.post("/{user_id}/activate", response_model=UserResponse)
def activate_user(user_id: str, principal: CurrentPrincipal, db: DatabaseSession):
    return UserService(db).set_active(principal, user_id, True)


@router.post("/{user_id}/deactivate", response_model=UserResponse)
def deactivate_user(user_id: str, principal: CurrentPrincipal, db: DatabaseSession):
    return UserService(db).set_active(principal, user_id, False)


@router.post("/{user_id}/roles", response_model=UserResponse)
def assign_roles(
    user_id: str,
    payload: UserRoleAssignmentRequest,
    principal: CurrentPrincipal,
    db: DatabaseSession,
):
    return UserService(db).assign_roles(principal, user_id, payload.role_codes)
