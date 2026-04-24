import json
from datetime import UTC, date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, ConflictError, NotFoundError, ValidationError
from app.core.permissions import require_permissions
from app.db.models.attendance import AttendanceDailySummary, AttendanceEvent, AttendanceSession
from app.db.models.team import TeamMember
from app.db.models.user import User
from app.repositories.attendance_repo import AttendanceRepository
from app.repositories.audit_repo import AuditRepository
from app.repositories.leave_repo import LeaveRepository
from app.repositories.shift_repo import ShiftRepository
from app.repositories.user_repo import UserRepository
from app.services.audit_service import AuditService
from app.services.auth_service import Principal
from app.utils.enums import AttendanceEventType, DailyAttendanceStatus


class AttendanceService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = AttendanceRepository(db)
        self.shift_repo = ShiftRepository(db)
        self.leave_repo = LeaveRepository(db)
        self.user_repo = UserRepository(db)
        self.audit_service = AuditService(AuditRepository(db))

    def clock_in(self, actor: Principal, occurred_at: datetime | None, work_mode: str | None) -> AttendanceSession:
        require_permissions(actor.permissions, {"attendance.clock"})
        if self.repo.get_open_session(actor.user.id):
            raise ConflictError("An open attendance session already exists")
        event_time = occurred_at or datetime.now(UTC)
        user = self.user_repo.get(actor.user.id)
        if not user:
            raise NotFoundError("User not found")
        policy = self.shift_repo.get_default_policy(user.organization_id)
        if work_mode == "remote" and policy and not policy.allow_remote_clock_in:
            raise ValidationError("Remote clock-in is not allowed by policy")
        assignment = self.shift_repo.get_assignment_for_date(actor.user.id, event_time.date())
        session = AttendanceSession(
            user_id=actor.user.id,
            shift_id=assignment.shift_id if assignment else None,
            started_at=event_time,
            status="clocked_in",
        )
        self.repo.add_session(session)
        self.repo.add_event(
            AttendanceEvent(
                user_id=actor.user.id,
                session_id=session.id,
                event_type=AttendanceEventType.CLOCK_IN,
                occurred_at=event_time,
                event_date=event_time.date(),
                work_mode=work_mode,
            )
        )
        self._recompute_summary(actor.user.id, event_time.date())
        self.audit_service.log_action(
            action="attendance.clock_in",
            resource_type="attendance_session",
            resource_id=session.id,
            actor_user_id=actor.user.id,
        )
        self.db.commit()
        return session

    def clock_out(self, actor: Principal, occurred_at: datetime | None, work_mode: str | None) -> AttendanceSession:
        require_permissions(actor.permissions, {"attendance.clock"})
        session = self.repo.get_open_session(actor.user.id)
        if not session:
            raise ConflictError("No open session to clock out")
        if session.break_started_at is not None:
            raise ConflictError("Cannot clock out while a break is active")
        event_time = occurred_at or datetime.now(UTC)
        started_at = self._as_utc(session.started_at)
        if event_time < started_at:
            raise ValidationError("Clock out cannot be earlier than clock in")
        session.ended_at = event_time
        session.status = "clocked_out"
        self.repo.add_event(
            AttendanceEvent(
                user_id=actor.user.id,
                session_id=session.id,
                event_type=AttendanceEventType.CLOCK_OUT,
                occurred_at=event_time,
                event_date=event_time.date(),
                work_mode=work_mode,
            )
        )
        self._recompute_summary(actor.user.id, session.started_at.date())
        self.audit_service.log_action(
            action="attendance.clock_out",
            resource_type="attendance_session",
            resource_id=session.id,
            actor_user_id=actor.user.id,
        )
        self.db.commit()
        return session

    def break_start(self, actor: Principal, occurred_at: datetime | None) -> AttendanceSession:
        require_permissions(actor.permissions, {"attendance.clock"})
        session = self.repo.get_open_session(actor.user.id)
        if not session:
            raise ConflictError("No open session")
        if session.break_started_at is not None:
            raise ConflictError("Break is already active")
        event_time = occurred_at or datetime.now(UTC)
        session.break_started_at = event_time
        session.status = "on_break"
        self.repo.add_event(
            AttendanceEvent(
                user_id=actor.user.id,
                session_id=session.id,
                event_type=AttendanceEventType.BREAK_START,
                occurred_at=event_time,
                event_date=event_time.date(),
            )
        )
        self.audit_service.log_action(
            action="attendance.break_start",
            resource_type="attendance_session",
            resource_id=session.id,
            actor_user_id=actor.user.id,
        )
        self.db.commit()
        return session

    def break_end(self, actor: Principal, occurred_at: datetime | None) -> AttendanceSession:
        require_permissions(actor.permissions, {"attendance.clock"})
        session = self.repo.get_open_session(actor.user.id)
        if not session or session.break_started_at is None:
            raise ConflictError("No active break")
        event_time = occurred_at or datetime.now(UTC)
        break_started_at = self._as_utc(session.break_started_at)
        if event_time < break_started_at:
            raise ValidationError("Break end cannot be earlier than break start")
        session.total_break_seconds += int((event_time - break_started_at).total_seconds())
        session.break_started_at = None
        session.status = "clocked_in"
        self.repo.add_event(
            AttendanceEvent(
                user_id=actor.user.id,
                session_id=session.id,
                event_type=AttendanceEventType.BREAK_END,
                occurred_at=event_time,
                event_date=event_time.date(),
            )
        )
        self._recompute_summary(actor.user.id, session.started_at.date())
        self.audit_service.log_action(
            action="attendance.break_end",
            resource_type="attendance_session",
            resource_id=session.id,
            actor_user_id=actor.user.id,
        )
        self.db.commit()
        return session

    def get_today(self, actor: Principal) -> AttendanceDailySummary:
        return self.repo.get_or_create_summary(actor.user.id, datetime.now(UTC).date())

    def get_history(self, actor: Principal):
        return {"sessions": self.repo.list_sessions(actor.user.id), "summaries": self.repo.list_summaries(actor.user.id)}

    def get_user_history(self, actor: Principal, user_id: str):
        if actor.user.id != user_id and "attendance.read_all" not in actor.permissions:
            require_permissions(actor.permissions, {"attendance.read_team"})
            team_user_ids = set(self._managed_user_ids(actor))
            if user_id not in team_user_ids:
                raise AuthorizationError("Not allowed to access this user's attendance")
        return {"sessions": self.repo.list_sessions(user_id), "summaries": self.repo.list_summaries(user_id)}

    def get_team_attendance(self, actor: Principal):
        require_permissions(actor.permissions, {"attendance.read_team"})
        user_ids = self._managed_user_ids(actor)
        if not user_ids:
            return []
        stmt = (
            select(AttendanceDailySummary, User)
            .join(User, AttendanceDailySummary.user_id == User.id)
            .where(AttendanceDailySummary.user_id.in_(user_ids))
            .order_by(AttendanceDailySummary.summary_date.desc())
        )
        rows = self.db.execute(stmt).all()
        return [
            {
                "user_id": user.id,
                "full_name": user.full_name,
                "summary_date": summary.summary_date,
                "status": summary.status,
                "worked_seconds": summary.worked_seconds,
            }
            for summary, user in rows
        ]

    def _managed_user_ids(self, actor: Principal) -> list[str]:
        if "attendance.read_all" in actor.permissions:
            return [user.id for user in self.user_repo.list()]
        if not actor.managed_team_ids:
            return []
        stmt = select(TeamMember.user_id).where(TeamMember.team_id.in_(actor.managed_team_ids))
        return list(self.db.scalars(stmt).all())

    def _recompute_summary(self, user_id: str, summary_date: date) -> AttendanceDailySummary:
        sessions = [
            session
            for session in self.repo.list_sessions(user_id)
            if self._as_utc(session.started_at).date() == summary_date
        ]
        summary = self.repo.get_or_create_summary(user_id, summary_date)
        if not sessions:
            summary.status = DailyAttendanceStatus.ABSENT
            summary.first_clock_in_at = None
            summary.last_clock_out_at = None
            summary.worked_seconds = 0
            summary.overtime_seconds = 0
            summary.policy_snapshot = json.dumps({"reason": "no_sessions"})
            return summary

        sessions.sort(key=lambda item: item.started_at)
        first = sessions[0]
        ended_sessions = [session for session in sessions if session.ended_at is not None]
        worked_seconds = 0
        for session in ended_sessions:
            worked_seconds += int(
                (self._as_utc(session.ended_at) - self._as_utc(session.started_at)).total_seconds()
            ) - session.total_break_seconds

        assignment = self.shift_repo.get_assignment_for_date(user_id, summary_date)
        shift = self.shift_repo.get(assignment.shift_id) if assignment else None
        user = self.user_repo.get(user_id)
        if not user:
            raise NotFoundError("User not found")
        policy = self.shift_repo.get_default_policy(user.organization_id)
        status = DailyAttendanceStatus.PRESENT
        overtime_seconds = 0
        policy_snapshot = {"worked_seconds": worked_seconds}
        if shift:
            shift_start = datetime.combine(summary_date, shift.start_time, tzinfo=UTC)
            shift_end = datetime.combine(summary_date, shift.end_time, tzinfo=UTC)
            first_started_at = self._as_utc(first.started_at)
            if first_started_at > shift_start and (
                first_started_at - shift_start
            ).total_seconds() > shift.grace_period_minutes * 60:
                status = DailyAttendanceStatus.LATE
            scheduled_seconds = int((shift_end - shift_start).total_seconds())
            threshold = scheduled_seconds + shift.overtime_threshold_minutes * 60
            overtime_seconds = max(worked_seconds - threshold, 0)
            policy_snapshot["shift_id"] = shift.id
        weekend_days = {5, 6}
        if policy:
            weekend_days = {int(item) for item in json.loads(policy.weekend_days_json)}
        if summary_date.weekday() in weekend_days and worked_seconds == 0:
            status = DailyAttendanceStatus.WEEKEND
        holiday = self.leave_repo.is_holiday(user.organization_id, summary_date)
        if holiday and worked_seconds == 0:
            status = DailyAttendanceStatus.HOLIDAY
        leaves = self.leave_repo.list_for_user(user_id)
        if any(leave.status == "approved" and leave.start_date <= summary_date <= leave.end_date for leave in leaves):
            status = DailyAttendanceStatus.ON_LEAVE
        if policy and worked_seconds > 0:
            if worked_seconds < policy.half_day_minutes * 60:
                status = DailyAttendanceStatus.HALF_DAY
            elif worked_seconds >= policy.full_day_minutes * 60 and status == DailyAttendanceStatus.ABSENT:
                status = DailyAttendanceStatus.PRESENT
            if not shift:
                overtime_seconds = max(worked_seconds - policy.standard_workday_minutes * 60, 0)
            policy_snapshot["policy_id"] = policy.id
        if worked_seconds == 0 and status == DailyAttendanceStatus.PRESENT:
            status = DailyAttendanceStatus.ABSENT
        summary.first_clock_in_at = self._as_utc(first.started_at)
        summary.last_clock_out_at = self._as_utc(ended_sessions[-1].ended_at) if ended_sessions else None
        summary.worked_seconds = max(worked_seconds, 0)
        summary.overtime_seconds = max(overtime_seconds, 0)
        summary.status = status
        summary.policy_snapshot = json.dumps(policy_snapshot)
        return summary

    def _as_utc(self, value: datetime | None) -> datetime:
        if value is None:
            raise ValidationError("Timestamp is required")
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value
