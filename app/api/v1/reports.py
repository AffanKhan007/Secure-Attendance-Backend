from datetime import date, timedelta

from fastapi import APIRouter, Query, Request

from app.api.deps import CurrentPrincipal, DatabaseSession, get_request_ip
from app.core.config import settings
from app.core.rate_limit import RateLimiter
from app.db.session import get_redis
from app.schemas.report import AttendanceReportItem
from app.services.report_service import ReportService

router = APIRouter()


def _throttle(request: Request):
    RateLimiter(get_redis()).hit(f"reports:{get_request_ip(request)}", settings.rate_limit_report_export)


@router.get("/attendance/daily", response_model=list[AttendanceReportItem])
def daily_report(request: Request, principal: CurrentPrincipal, db: DatabaseSession, target_date: date = Query(default_factory=date.today)):
    _throttle(request)
    return ReportService(db).attendance_report(principal, start_date=target_date, end_date=target_date)


@router.get("/attendance/weekly", response_model=list[AttendanceReportItem])
def weekly_report(request: Request, principal: CurrentPrincipal, db: DatabaseSession, target_date: date = Query(default_factory=date.today)):
    _throttle(request)
    start = target_date - timedelta(days=target_date.weekday())
    return ReportService(db).attendance_report(principal, start_date=start, end_date=start + timedelta(days=6))


@router.get("/attendance/monthly", response_model=list[AttendanceReportItem])
def monthly_report(request: Request, principal: CurrentPrincipal, db: DatabaseSession, year: int = Query(...), month: int = Query(..., ge=1, le=12)):
    _throttle(request)
    start = date(year, month, 1)
    end = date(year + (month // 12), (month % 12) + 1, 1) - timedelta(days=1)
    return ReportService(db).attendance_report(principal, start_date=start, end_date=end)


@router.get("/attendance/overtime", response_model=list[AttendanceReportItem])
def overtime_report(request: Request, principal: CurrentPrincipal, db: DatabaseSession, start_date: date, end_date: date):
    _throttle(request)
    return ReportService(db).overtime_report(principal, start_date=start_date, end_date=end_date)


@router.get("/attendance/late-arrivals", response_model=list[AttendanceReportItem])
def late_arrivals_report(request: Request, principal: CurrentPrincipal, db: DatabaseSession, start_date: date, end_date: date):
    _throttle(request)
    return ReportService(db).attendance_report(principal, start_date=start_date, end_date=end_date, status="late")


@router.get("/attendance/absences", response_model=list[AttendanceReportItem])
def absences_report(request: Request, principal: CurrentPrincipal, db: DatabaseSession, start_date: date, end_date: date):
    _throttle(request)
    return ReportService(db).attendance_report(principal, start_date=start_date, end_date=end_date, status="absent")


@router.get("/attendance/team-summary", response_model=list[AttendanceReportItem])
def team_summary_report(
    request: Request,
    principal: CurrentPrincipal,
    db: DatabaseSession,
    start_date: date,
    end_date: date,
):
    _throttle(request)
    return ReportService(db).team_summary_report(principal, start_date=start_date, end_date=end_date)
