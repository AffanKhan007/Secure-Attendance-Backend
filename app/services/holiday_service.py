from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.permissions import require_permissions
from app.db.models.leave import Holiday
from app.repositories.audit_repo import AuditRepository
from app.repositories.leave_repo import LeaveRepository
from app.services.audit_service import AuditService
from app.services.auth_service import Principal


class HolidayService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = LeaveRepository(db)
        self.audit_service = AuditService(AuditRepository(db))

    def list_holidays(self, actor: Principal, organization_id: str | None = None):
        require_permissions(actor.permissions, {"attendance.read_self"})
        return self.repo.list_holidays(organization_id)

    def create_holiday(self, actor: Principal, payload) -> Holiday:
        require_permissions(actor.permissions, {"holiday.manage"})
        holiday = Holiday(**payload.model_dump())
        self.repo.add_holiday(holiday)
        self.audit_service.log_action(
            action="holiday.created",
            resource_type="holiday",
            resource_id=holiday.id,
            actor_user_id=actor.user.id,
            detail=holiday.name,
        )
        self.db.commit()
        return holiday

    def update_holiday(self, actor: Principal, holiday_id: str, payload) -> Holiday:
        require_permissions(actor.permissions, {"holiday.manage"})
        holiday = self.repo.get_holiday(holiday_id)
        if not holiday:
            raise NotFoundError("Holiday not found")
        for field, value in payload.model_dump(exclude_none=True).items():
            setattr(holiday, field, value)
        self.audit_service.log_action(
            action="holiday.updated",
            resource_type="holiday",
            resource_id=holiday.id,
            actor_user_id=actor.user.id,
        )
        self.db.commit()
        return holiday
