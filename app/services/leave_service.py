from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, NotFoundError, ValidationError
from app.core.permissions import require_permissions
from app.core.security import now_utc
from app.db.models.leave import LeaveRequest
from app.repositories.audit_repo import AuditRepository
from app.repositories.leave_repo import LeaveRepository
from app.services.attendance_service import AttendanceService
from app.services.audit_service import AuditService
from app.services.auth_service import Principal
from app.utils.enums import LeaveStatus


class LeaveService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = LeaveRepository(db)
        self.audit_service = AuditService(AuditRepository(db))
        self.attendance_service = AttendanceService(db)

    def create(self, actor: Principal, payload) -> LeaveRequest:
        require_permissions(actor.permissions, {"leave.apply_self"})
        if payload.end_date < payload.start_date:
            raise ValidationError("Leave end date must be on or after start date")
        if not self.repo.get_type(payload.leave_type_id):
            raise ValidationError("Leave type not found")
        leave = LeaveRequest(user_id=actor.user.id, **payload.model_dump())
        self.repo.add_request(leave)
        self.audit_service.log_action(
            action="leave.requested",
            resource_type="leave_request",
            resource_id=leave.id,
            actor_user_id=actor.user.id,
        )
        self.db.commit()
        return leave

    def list_me(self, actor: Principal):
        return self.repo.list_for_user(actor.user.id)

    def list_team(self, actor: Principal):
        require_permissions(actor.permissions, {"leave.approve_team"})
        return self.repo.list_for_users(self.attendance_service._managed_user_ids(actor))

    def review(self, actor: Principal, leave_id: str, approved: bool, note: str | None):
        require_permissions(actor.permissions, {"leave.approve_team"})
        leave = self.repo.get(leave_id)
        if not leave:
            raise NotFoundError("Leave request not found")
        managed_user_ids = set(self.attendance_service._managed_user_ids(actor))
        if "attendance.read_all" not in actor.permissions and leave.user_id not in managed_user_ids:
            raise AuthorizationError("Cannot review this leave request")
        if leave.status != LeaveStatus.PENDING:
            raise ValidationError("Leave request is already finalized")
        leave.status = LeaveStatus.APPROVED if approved else LeaveStatus.REJECTED
        leave.reviewed_by_user_id = actor.user.id
        leave.reviewed_at = now_utc()
        leave.review_note = note
        self.audit_service.log_action(
            action="leave.approved" if approved else "leave.rejected",
            resource_type="leave_request",
            resource_id=leave.id,
            actor_user_id=actor.user.id,
        )
        self.db.commit()
        return leave
