from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, NotFoundError, ValidationError
from app.core.permissions import require_permissions
from app.core.security import now_utc
from app.db.models.attendance import OvertimeRequest
from app.repositories.attendance_repo import AttendanceRepository
from app.repositories.audit_repo import AuditRepository
from app.services.attendance_service import AttendanceService
from app.services.audit_service import AuditService
from app.services.auth_service import Principal


class OvertimeService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = AttendanceRepository(db)
        self.attendance_service = AttendanceService(db)
        self.audit_service = AuditService(AuditRepository(db))

    def create(self, actor: Principal, payload) -> OvertimeRequest:
        require_permissions(actor.permissions, {"overtime.request_self"})
        summary = self.repo.get_summary(payload.summary_id)
        if not summary or summary.user_id != actor.user.id:
            raise ValidationError("Attendance summary not found for user")
        if summary.overtime_seconds <= 0:
            raise ValidationError("No overtime is available for this summary")
        request = OvertimeRequest(user_id=actor.user.id, **payload.model_dump())
        self.repo.add_overtime_request(request)
        self.audit_service.log_action(
            action="overtime.requested",
            resource_type="overtime_request",
            resource_id=request.id,
            actor_user_id=actor.user.id,
        )
        self.db.commit()
        return request

    def list_me(self, actor: Principal):
        require_permissions(actor.permissions, {"overtime.request_self"})
        return self.repo.list_overtime_for_user(actor.user.id)

    def list_team(self, actor: Principal):
        require_permissions(actor.permissions, {"overtime.approve_team"})
        return self.repo.list_overtime_for_users(self.attendance_service._managed_user_ids(actor))

    def review(self, actor: Principal, overtime_id: str, approved: bool, note: str | None):
        require_permissions(actor.permissions, {"overtime.approve_team"})
        request = self.repo.get_overtime_request(overtime_id)
        if not request:
            raise NotFoundError("Overtime request not found")
        summary = self.repo.get_summary(request.summary_id)
        if not summary:
            raise NotFoundError("Attendance summary not found")
        managed_user_ids = set(self.attendance_service._managed_user_ids(actor))
        if "attendance.read_all" not in actor.permissions and request.user_id not in managed_user_ids:
            raise AuthorizationError("Cannot review this overtime request")
        if request.status != "pending":
            raise ValidationError("Overtime request is already finalized")
        request.status = "approved" if approved else "rejected"
        request.reviewed_by_user_id = actor.user.id
        request.reviewed_at = now_utc()
        request.review_note = note
        self.audit_service.log_action(
            action="overtime.approved" if approved else "overtime.rejected",
            resource_type="overtime_request",
            resource_id=request.id,
            actor_user_id=actor.user.id,
        )
        self.db.commit()
        return request
