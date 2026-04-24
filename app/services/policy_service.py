from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationError
from app.core.permissions import require_permissions
from app.db.models.shift import AttendancePolicy
from app.repositories.audit_repo import AuditRepository
from app.repositories.shift_repo import ShiftRepository
from app.services.audit_service import AuditService
from app.services.auth_service import Principal


class PolicyService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = ShiftRepository(db)
        self.audit_service = AuditService(AuditRepository(db))

    def list_policies(self, actor: Principal, organization_id: str | None = None):
        require_permissions(actor.permissions, {"attendance.read_self"})
        return self.repo.list_policies(organization_id)

    def create_policy(self, actor: Principal, payload) -> AttendancePolicy:
        require_permissions(actor.permissions, {"policy.manage"})
        if payload.full_day_minutes < payload.half_day_minutes:
            raise ValidationError("Full day minutes must be greater than or equal to half day minutes")
        policy = AttendancePolicy(**payload.model_dump())
        if policy.is_default:
            self._clear_default_policy(policy.organization_id)
        self.repo.add_policy(policy)
        self.audit_service.log_action(
            action="attendance_policy.created",
            resource_type="attendance_policy",
            resource_id=policy.id,
            actor_user_id=actor.user.id,
            detail=policy.name,
        )
        self.db.commit()
        return policy

    def update_policy(self, actor: Principal, policy_id: str, payload) -> AttendancePolicy:
        require_permissions(actor.permissions, {"policy.manage"})
        policy = self.repo.get_policy(policy_id)
        if not policy:
            raise NotFoundError("Attendance policy not found")
        updates = payload.model_dump(exclude_none=True)
        future_full_day = updates.get("full_day_minutes", policy.full_day_minutes)
        future_half_day = updates.get("half_day_minutes", policy.half_day_minutes)
        if future_full_day < future_half_day:
            raise ValidationError("Full day minutes must be greater than or equal to half day minutes")
        if updates.get("is_default") is True:
            self._clear_default_policy(policy.organization_id)
        for field, value in updates.items():
            setattr(policy, field, value)
        self.audit_service.log_action(
            action="attendance_policy.updated",
            resource_type="attendance_policy",
            resource_id=policy.id,
            actor_user_id=actor.user.id,
        )
        self.db.commit()
        return policy

    def _clear_default_policy(self, organization_id: str) -> None:
        current = self.repo.get_default_policy(organization_id)
        if current:
            current.is_default = False
