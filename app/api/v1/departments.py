from fastapi import APIRouter

from app.api.deps import CurrentPrincipal, DatabaseSession
from app.schemas.department import (
    DepartmentCreateRequest,
    DepartmentResponse,
    DepartmentUpdateRequest,
)
from app.services.team_service import TeamService

router = APIRouter()


@router.get("", response_model=list[DepartmentResponse])
def list_departments(principal: CurrentPrincipal, db: DatabaseSession):
    return TeamService(db).list_departments(principal)


@router.post("", response_model=DepartmentResponse)
def create_department(payload: DepartmentCreateRequest, principal: CurrentPrincipal, db: DatabaseSession):
    return TeamService(db).create_department(principal, payload)


@router.patch("/{department_id}", response_model=DepartmentResponse)
def update_department(
    department_id: str,
    payload: DepartmentUpdateRequest,
    principal: CurrentPrincipal,
    db: DatabaseSession,
):
    return TeamService(db).update_department(principal, department_id, payload)
