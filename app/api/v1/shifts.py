from fastapi import APIRouter

from app.api.deps import CurrentPrincipal, DatabaseSession
from app.schemas.shift import (
    ShiftAssignmentRequest,
    ShiftCreateRequest,
    ShiftResponse,
    ShiftUpdateRequest,
)
from app.services.shift_service import ShiftService

router = APIRouter()


@router.get("", response_model=list[ShiftResponse])
def list_shifts(principal: CurrentPrincipal, db: DatabaseSession):
    return ShiftService(db).list_shifts(principal)


@router.post("", response_model=ShiftResponse)
def create_shift(payload: ShiftCreateRequest, principal: CurrentPrincipal, db: DatabaseSession):
    return ShiftService(db).create_shift(principal, payload)


@router.patch("/{shift_id}", response_model=ShiftResponse)
def update_shift(shift_id: str, payload: ShiftUpdateRequest, principal: CurrentPrincipal, db: DatabaseSession):
    return ShiftService(db).update_shift(principal, shift_id, payload)


@router.post("/assignments", response_model=dict)
def assign_shift(payload: ShiftAssignmentRequest, principal: CurrentPrincipal, db: DatabaseSession):
    assignment = ShiftService(db).assign_shift(
        principal,
        user_id=payload.user_id,
        shift_id=payload.shift_id,
        effective_from=payload.effective_from,
        effective_to=payload.effective_to,
    )
    return {"id": assignment.id}
