from fastapi import APIRouter, Query

from app.api.deps import CurrentPrincipal, DatabaseSession
from app.schemas.policy import (
    AttendancePolicyCreateRequest,
    AttendancePolicyResponse,
    AttendancePolicyUpdateRequest,
)
from app.services.policy_service import PolicyService

router = APIRouter()


@router.get("", response_model=list[AttendancePolicyResponse])
def list_policies(
    principal: CurrentPrincipal,
    db: DatabaseSession,
    organization_id: str | None = Query(default=None),
):
    return PolicyService(db).list_policies(principal, organization_id)


@router.post("", response_model=AttendancePolicyResponse)
def create_policy(payload: AttendancePolicyCreateRequest, principal: CurrentPrincipal, db: DatabaseSession):
    return PolicyService(db).create_policy(principal, payload)


@router.patch("/{policy_id}", response_model=AttendancePolicyResponse)
def update_policy(
    policy_id: str,
    payload: AttendancePolicyUpdateRequest,
    principal: CurrentPrincipal,
    db: DatabaseSession,
):
    return PolicyService(db).update_policy(principal, policy_id, payload)
