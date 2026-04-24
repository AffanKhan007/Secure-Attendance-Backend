from fastapi import APIRouter

from app.api.deps import CurrentPrincipal, DatabaseSession
from app.schemas.correction import (
    CorrectionCreateRequest,
    CorrectionResponse,
    CorrectionReviewRequest,
)
from app.services.correction_service import CorrectionService

router = APIRouter()


@router.post("", response_model=CorrectionResponse)
def create_correction(payload: CorrectionCreateRequest, principal: CurrentPrincipal, db: DatabaseSession):
    return CorrectionService(db).create(principal, payload)


@router.get("/me", response_model=list[CorrectionResponse])
def my_corrections(principal: CurrentPrincipal, db: DatabaseSession):
    return CorrectionService(db).list_me(principal)


@router.get("/team", response_model=list[CorrectionResponse])
def team_corrections(principal: CurrentPrincipal, db: DatabaseSession):
    return CorrectionService(db).list_team(principal)


@router.post("/{correction_id}/approve", response_model=CorrectionResponse)
def approve_correction(
    correction_id: str,
    payload: CorrectionReviewRequest,
    principal: CurrentPrincipal,
    db: DatabaseSession,
):
    return CorrectionService(db).review(principal, correction_id, True, payload.note)


@router.post("/{correction_id}/reject", response_model=CorrectionResponse)
def reject_correction(
    correction_id: str,
    payload: CorrectionReviewRequest,
    principal: CurrentPrincipal,
    db: DatabaseSession,
):
    return CorrectionService(db).review(principal, correction_id, False, payload.note)
