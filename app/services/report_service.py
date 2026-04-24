from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.permissions import require_permissions
from app.db.models.attendance import AttendanceDailySummary
from app.db.models.user import User
from app.services.auth_service import Principal


class ReportService:
    def __init__(self, db: Session):
        self.db = db

    def attendance_report(self, actor: Principal, *, start_date: date, end_date: date, status: str | None = None):
        require_permissions(actor.permissions, {"report.export"})
        stmt = (
            select(AttendanceDailySummary, User)
            .join(User, User.id == AttendanceDailySummary.user_id)
            .where(AttendanceDailySummary.summary_date >= start_date, AttendanceDailySummary.summary_date <= end_date)
            .order_by(AttendanceDailySummary.summary_date.desc(), User.full_name)
        )
        if status:
            stmt = stmt.where(AttendanceDailySummary.status == status)
        rows = self.db.execute(stmt).all()
        return [
            {
                "date": summary.summary_date,
                "user_id": user.id,
                "full_name": user.full_name,
                "status": summary.status,
                "worked_seconds": summary.worked_seconds,
                "overtime_seconds": summary.overtime_seconds,
            }
            for summary, user in rows
        ]

    def overtime_report(self, actor: Principal, *, start_date: date, end_date: date):
        require_permissions(actor.permissions, {"report.export"})
        stmt = (
            select(AttendanceDailySummary, User)
            .join(User, User.id == AttendanceDailySummary.user_id)
            .where(
                AttendanceDailySummary.summary_date >= start_date,
                AttendanceDailySummary.summary_date <= end_date,
                AttendanceDailySummary.overtime_seconds > 0,
            )
            .order_by(AttendanceDailySummary.summary_date.desc(), User.full_name)
        )
        rows = self.db.execute(stmt).all()
        return [
            {
                "date": summary.summary_date,
                "user_id": user.id,
                "full_name": user.full_name,
                "status": summary.status,
                "worked_seconds": summary.worked_seconds,
                "overtime_seconds": summary.overtime_seconds,
            }
            for summary, user in rows
        ]

    def team_summary_report(self, actor: Principal, *, start_date: date, end_date: date):
        require_permissions(actor.permissions, {"report.export"})
        stmt = (
            select(
                User.id,
                User.full_name,
                AttendanceDailySummary.status,
                AttendanceDailySummary.worked_seconds,
                AttendanceDailySummary.overtime_seconds,
            )
            .join(AttendanceDailySummary, AttendanceDailySummary.user_id == User.id)
            .where(
                AttendanceDailySummary.summary_date >= start_date,
                AttendanceDailySummary.summary_date <= end_date,
            )
        )
        rows = self.db.execute(stmt).all()
        return [
            {
                "date": start_date,
                "user_id": user_id,
                "full_name": full_name,
                "status": status,
                "worked_seconds": worked_seconds,
                "overtime_seconds": overtime_seconds,
            }
            for user_id, full_name, status, worked_seconds, overtime_seconds in rows
        ]
