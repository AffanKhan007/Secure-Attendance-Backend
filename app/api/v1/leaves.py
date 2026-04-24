from fastapi import APIRouter

from app.api.deps import CurrentPrincipal, DatabaseSession
from app.schemas.leave import LeaveRequestCreate, LeaveRequestResponse, LeaveReviewRequest
from app.services.leave_service import LeaveService

router = APIRouter()


@router.post("", response_model=LeaveRequestResponse)
def create_leave(payload: LeaveRequestCreate, principal: CurrentPrincipal, db: DatabaseSession):
    return LeaveService(db).create(principal, payload)


@router.get("/me", response_model=list[LeaveRequestResponse])
def my_leaves(principal: CurrentPrincipal, db: DatabaseSession):
    return LeaveService(db).list_me(principal)


@router.get("/team", response_model=list[LeaveRequestResponse])
def team_leaves(principal: CurrentPrincipal, db: DatabaseSession):
    return LeaveService(db).list_team(principal)


@router.post("/{leave_id}/approve", response_model=LeaveRequestResponse)
def approve_leave(leave_id: str, payload: LeaveReviewRequest, principal: CurrentPrincipal, db: DatabaseSession):
    return LeaveService(db).review(principal, leave_id, True, payload.note)


@router.post("/{leave_id}/reject", response_model=LeaveRequestResponse)
def reject_leave(leave_id: str, payload: LeaveReviewRequest, principal: CurrentPrincipal, db: DatabaseSession):
    return LeaveService(db).review(principal, leave_id, False, payload.note)
