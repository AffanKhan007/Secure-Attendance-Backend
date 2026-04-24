from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationError
from app.core.permissions import require_permissions
from app.core.security import hash_password
from app.db.models.employee_profile import EmployeeProfile
from app.db.models.user import User
from app.repositories.audit_repo import AuditRepository
from app.repositories.user_repo import UserRepository
from app.services.audit_service import AuditService
from app.services.auth_service import Principal


class UserService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = UserRepository(db)
        self.audit_service = AuditService(AuditRepository(db))

    def create_user(self, actor: Principal, payload) -> User:
        require_permissions(actor.permissions, {"user.manage"})
        if self.repo.get_by_email(payload.email):
            raise ValidationError("Email is already in use")
        user = User(
            organization_id=payload.organization_id,
            email=payload.email,
            employee_code=payload.employee_code,
            full_name=payload.full_name,
            password_hash=hash_password(payload.password),
            manager_user_id=payload.manager_user_id,
            require_mfa=payload.require_mfa,
        )
        self.repo.add(user)
        profile = EmployeeProfile(user_id=user.id, work_mode="onsite")
        self.repo.create_profile(profile)
        self.audit_service.log_action(
            action="user.created",
            resource_type="user",
            resource_id=user.id,
            actor_user_id=actor.user.id,
            detail=user.email,
        )
        self.db.commit()
        self.db.refresh(user)
        return user

    def get_user(self, actor: Principal, user_id: str) -> User:
        if actor.user.id != user_id:
            require_permissions(actor.permissions, {"user.manage"})
        user = self.repo.get(user_id)
        if not user:
            raise NotFoundError("User not found")
        return user

    def update_user(self, actor: Principal, user_id: str, payload) -> User:
        require_permissions(actor.permissions, {"user.manage"})
        user = self.repo.get(user_id)
        if not user:
            raise NotFoundError("User not found")
        for field in ("full_name", "manager_user_id", "require_mfa", "is_active"):
            value = getattr(payload, field)
            if value is not None:
                setattr(user, field, value)
        self.audit_service.log_action(
            action="user.updated",
            resource_type="user",
            resource_id=user.id,
            actor_user_id=actor.user.id,
        )
        self.db.commit()
        self.db.refresh(user)
        return user

    def set_active(self, actor: Principal, user_id: str, active: bool) -> User:
        require_permissions(actor.permissions, {"user.manage"})
        user = self.repo.get(user_id)
        if not user:
            raise NotFoundError("User not found")
        user.is_active = active
        self.audit_service.log_security_event(
            event_type="user_deactivated" if not active else "user_activated",
            actor_user_id=actor.user.id,
            detail=user.id,
        )
        self.db.commit()
        return user

    def assign_roles(self, actor: Principal, user_id: str, role_codes: list[str]) -> User:
        require_permissions(actor.permissions, {"user.manage"})
        user = self.repo.get(user_id)
        if not user:
            raise NotFoundError("User not found")
        roles = self.repo.get_roles_by_codes(role_codes)
        if len(roles) != len(set(role_codes)):
            raise ValidationError("One or more roles are invalid")
        self.repo.clear_roles(user_id)
        for role in roles:
            self.repo.add_role(user_id, role.id, actor.user.id)
        if "admin" in role_codes:
            user.require_mfa = True
        self.audit_service.log_action(
            action="user.roles_assigned",
            resource_type="user",
            resource_id=user.id,
            actor_user_id=actor.user.id,
            detail=",".join(role_codes),
        )
        self.db.commit()
        return user
