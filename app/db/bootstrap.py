from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.constants import DEFAULT_PERMISSIONS, DEFAULT_ROLE_PERMISSIONS
from app.core.security import hash_password
from app.db.models.auth_provider import AuthProvider
from app.db.models.employee_profile import EmployeeProfile
from app.db.models.leave import LeaveType
from app.db.models.permission import Permission
from app.db.models.role import Role, RolePermission, UserRole
from app.db.models.shift import AttendancePolicy
from app.db.models.team import Organization
from app.db.models.user import User


def seed_reference_data(db: Session) -> None:
    provider = db.scalar(select(AuthProvider).where(AuthProvider.name == "local"))
    if not provider:
        db.add(AuthProvider(name="local", provider_type="local", is_enabled=True))
        db.add(AuthProvider(name="oidc", provider_type="oidc", is_enabled=False))
        db.add(AuthProvider(name="saml", provider_type="saml", is_enabled=False))
        db.flush()

    permissions_by_code: dict[str, Permission] = {}
    for code, description in DEFAULT_PERMISSIONS.items():
        permission = db.scalar(select(Permission).where(Permission.code == code))
        if not permission:
            permission = Permission(code=code, description=description)
            db.add(permission)
            db.flush()
        permissions_by_code[code] = permission

    roles_by_code: dict[str, Role] = {}
    for role_code in DEFAULT_ROLE_PERMISSIONS:
        role = db.scalar(select(Role).where(Role.code == role_code))
        if not role:
            role = Role(code=role_code, name=role_code.title(), description=f"Default {role_code} role")
            db.add(role)
            db.flush()
        roles_by_code[role_code] = role

    for role_code, permission_codes in DEFAULT_ROLE_PERMISSIONS.items():
        role = roles_by_code[role_code]
        for permission_code in permission_codes:
            permission = permissions_by_code[permission_code]
            exists = db.scalar(
                select(RolePermission).where(RolePermission.role_id == role.id, RolePermission.permission_id == permission.id)
            )
            if not exists:
                db.add(RolePermission(role_id=role.id, permission_id=permission.id))

    organization = db.scalar(select(Organization).where(Organization.code == "DEFAULT"))
    if not organization:
        organization = Organization(code="DEFAULT", name="Default Organization")
        db.add(organization)
        db.flush()

    admin = db.scalar(select(User).where(User.email == settings.first_superuser_email))
    if not admin:
        admin = User(
            organization_id=organization.id,
            email=settings.first_superuser_email,
            employee_code=settings.first_superuser_employee_code,
            full_name="Platform Administrator",
            password_hash=hash_password(settings.first_superuser_password),
            require_mfa=True,
        )
        db.add(admin)
        db.flush()
        db.add(EmployeeProfile(user_id=admin.id, work_mode="onsite"))

    admin_role = roles_by_code["admin"]
    admin_assignment = db.scalar(
        select(UserRole).where(UserRole.user_id == admin.id, UserRole.role_id == admin_role.id)
    )
    if not admin_assignment:
        db.add(UserRole(user_id=admin.id, role_id=admin_role.id))

    if not db.scalar(select(LeaveType).where(LeaveType.organization_id == organization.id, LeaveType.code == "annual")):
        db.add(LeaveType(organization_id=organization.id, code="annual", name="Annual Leave", is_paid=True))
        db.add(LeaveType(organization_id=organization.id, code="sick", name="Sick Leave", is_paid=True))
        db.add(LeaveType(organization_id=organization.id, code="unpaid", name="Unpaid Leave", is_paid=False))

    default_policy = db.scalar(
        select(AttendancePolicy).where(
            AttendancePolicy.organization_id == organization.id,
            AttendancePolicy.is_default.is_(True),
        )
    )
    if not default_policy:
        db.add(
            AttendancePolicy(
                organization_id=organization.id,
                name="Default Attendance Policy",
                description="Standard organization-level attendance policy",
                standard_workday_minutes=480,
                full_day_minutes=480,
                half_day_minutes=240,
                late_grace_minutes=10,
                early_departure_grace_minutes=10,
                require_overtime_approval=True,
                allow_remote_clock_in=True,
                weekend_days_json="[5, 6]",
                is_default=True,
            )
        )

    db.commit()
