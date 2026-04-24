from fastapi import APIRouter

from app.api.deps import CurrentPrincipal, DatabaseSession
from app.schemas.attendance import (
    AttendanceActionRequest,
    AttendanceHistoryResponse,
    AttendanceSessionResponse,
    AttendanceSummaryResponse,
    TeamAttendanceItem,
)
from app.services.attendance_service import AttendanceService

router = APIRouter()


@router.post("/clock-in", response_model=AttendanceSessionResponse)
def clock_in(payload: AttendanceActionRequest, principal: CurrentPrincipal, db: DatabaseSession):
    return AttendanceService(db).clock_in(principal, payload.occurred_at, payload.work_mode)


@router.post("/clock-out", response_model=AttendanceSessionResponse)
def clock_out(payload: AttendanceActionRequest, principal: CurrentPrincipal, db: DatabaseSession):
    return AttendanceService(db).clock_out(principal, payload.occurred_at, payload.work_mode)


@router.post("/break-start", response_model=AttendanceSessionResponse)
def break_start(payload: AttendanceActionRequest, principal: CurrentPrincipal, db: DatabaseSession):
    return AttendanceService(db).break_start(principal, payload.occurred_at)


@router.post("/break-end", response_model=AttendanceSessionResponse)
def break_end(payload: AttendanceActionRequest, principal: CurrentPrincipal, db: DatabaseSession):
    return AttendanceService(db).break_end(principal, payload.occurred_at)


@router.get("/me/today", response_model=AttendanceSummaryResponse)
def my_today(principal: CurrentPrincipal, db: DatabaseSession):
    return AttendanceService(db).get_today(principal)


@router.get("/me/history", response_model=AttendanceHistoryResponse)
def my_history(principal: CurrentPrincipal, db: DatabaseSession):
    return AttendanceService(db).get_history(principal)


@router.get("/team", response_model=list[TeamAttendanceItem])
def team_attendance(principal: CurrentPrincipal, db: DatabaseSession):
    return AttendanceService(db).get_team_attendance(principal)


@router.get("/users/{user_id}", response_model=AttendanceHistoryResponse)
def user_attendance(user_id: str, principal: CurrentPrincipal, db: DatabaseSession):
    return AttendanceService(db).get_user_history(principal, user_id)
