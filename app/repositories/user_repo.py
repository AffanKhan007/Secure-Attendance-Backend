from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.db.models.employee_profile import EmployeeProfile
from app.db.models.permission import Permission
from app.db.models.role import Role, RolePermission, UserRole
from app.db.models.team import Team, TeamMember
from app.db.models.user import User


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(self, user: User) -> User:
        self.db.add(user)
        self.db.flush()
        return user

    def get(self, user_id: str) -> User | None:
        return self.db.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        return self.db.scalar(select(User).where(User.email == email))

    def list(self) -> Sequence[User]:
        return self.db.scalars(select(User).order_by(User.full_name)).all()

    def create_profile(self, profile: EmployeeProfile) -> EmployeeProfile:
        self.db.add(profile)
        self.db.flush()
        return profile

    def get_permissions(self, user_id: str) -> list[str]:
        stmt = (
            select(Permission.code)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .join(UserRole, UserRole.role_id == RolePermission.role_id)
            .where(UserRole.user_id == user_id)
        )
        return list(self.db.scalars(stmt).all())

    def get_roles(self, user_id: str) -> list[str]:
        stmt = select(Role.code).join(UserRole, UserRole.role_id == Role.id).where(UserRole.user_id == user_id)
        return list(self.db.scalars(stmt).all())

    def clear_roles(self, user_id: str) -> None:
        self.db.query(UserRole).filter(UserRole.user_id == user_id).delete()

    def add_role(self, user_id: str, role_id: str, assigned_by_user_id: str | None) -> UserRole:
        record = UserRole(user_id=user_id, role_id=role_id, assigned_by_user_id=assigned_by_user_id)
        self.db.add(record)
        self.db.flush()
        return record

    def get_roles_by_codes(self, codes: list[str]) -> list[Role]:
        return list(self.db.scalars(select(Role).where(Role.code.in_(codes))).all())

    def get_managed_team_ids(self, user_id: str) -> list[str]:
        return list(self.db.scalars(select(Team.id).where(Team.manager_user_id == user_id)).all())

    def get_team_member_user_ids(self, team_ids: list[str]) -> list[str]:
        if not team_ids:
            return []
        return list(self.db.scalars(select(TeamMember.user_id).where(TeamMember.team_id.in_(team_ids))).all())

    def base_query(self) -> Select[tuple[User]]:
        return select(User)
