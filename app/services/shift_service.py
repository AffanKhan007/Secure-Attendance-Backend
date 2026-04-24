from datetime import date

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.permissions import require_permissions
from app.db.models.shift import Shift, ShiftAssignment
from app.repositories.audit_repo import AuditRepository
from app.repositories.shift_repo import ShiftRepository
from app.services.audit_service import AuditService
from app.services.auth_service import Principal


class ShiftService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = ShiftRepository(db)
        self.audit_service = AuditService(AuditRepository(db))

    def list_shifts(self, actor: Principal):
        require_permissions(actor.permissions, {"attendance.read_self"})
        return self.repo.list()

    def create_shift(self, actor: Principal, payload) -> Shift:
        require_permissions(actor.permissions, {"shift.manage"})
        shift = Shift(**payload.model_dump())
        self.repo.add(shift)
        self.audit_service.log_action(
            action="shift.created",
            resource_type="shift",
            resource_id=shift.id,
            actor_user_id=actor.user.id,
            detail=shift.name,
        )
        self.db.commit()
        return shift

    def update_shift(self, actor: Principal, shift_id: str, payload) -> Shift:
        require_permissions(actor.permissions, {"shift.manage"})
        shift = self.repo.get(shift_id)
        if not shift:
            raise NotFoundError("Shift not found")
        for field, value in payload.model_dump(exclude_none=True).items():
            setattr(shift, field, value)
        self.audit_service.log_action(
            action="shift.updated",
            resource_type="shift",
            resource_id=shift.id,
            actor_user_id=actor.user.id,
        )
        self.db.commit()
        return shift

    def assign_shift(self, actor: Principal, *, user_id: str, shift_id: str, effective_from: date, effective_to: date | None):
        require_permissions(actor.permissions, {"shift.manage"})
        if not self.repo.get(shift_id):
            raise NotFoundError("Shift not found")
        assignment = ShiftAssignment(
            user_id=user_id,
            shift_id=shift_id,
            effective_from=effective_from,
            effective_to=effective_to,
        )
        self.repo.add_assignment(assignment)
        self.audit_service.log_action(
            action="shift.assigned",
            resource_type="shift_assignment",
            resource_id=assignment.id,
            actor_user_id=actor.user.id,
            detail=f"{user_id}:{shift_id}",
        )
        self.db.commit()
        return assignment
