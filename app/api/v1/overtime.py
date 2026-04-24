from fastapi import APIRouter

from app.api.deps import CurrentPrincipal, DatabaseSession
from app.schemas.overtime import (
    OvertimeRequestCreate,
    OvertimeRequestResponse,
    OvertimeReviewRequest,
)
from app.services.overtime_service import OvertimeService

router = APIRouter()


@router.post("", response_model=OvertimeRequestResponse)
def create_overtime(payload: OvertimeRequestCreate, principal: CurrentPrincipal, db: DatabaseSession):
    return OvertimeService(db).create(principal, payload)


@router.get("/me", response_model=list[OvertimeRequestResponse])
def my_overtime(principal: CurrentPrincipal, db: DatabaseSession):
    return OvertimeService(db).list_me(principal)


@router.get("/team", response_model=list[OvertimeRequestResponse])
def team_overtime(principal: CurrentPrincipal, db: DatabaseSession):
    return OvertimeService(db).list_team(principal)


@router.post("/{overtime_id}/approve", response_model=OvertimeRequestResponse)
def approve_overtime(
    overtime_id: str,
    payload: OvertimeReviewRequest,
    principal: CurrentPrincipal,
    db: DatabaseSession,
):
    return OvertimeService(db).review(principal, overtime_id, True, payload.note)


@router.post("/{overtime_id}/reject", response_model=OvertimeRequestResponse)
def reject_overtime(
    overtime_id: str,
    payload: OvertimeReviewRequest,
    principal: CurrentPrincipal,
    db: DatabaseSession,
):
    return OvertimeService(db).review(principal, overtime_id, False, payload.note)
