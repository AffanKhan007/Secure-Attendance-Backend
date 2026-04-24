from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.permissions import require_permissions
from app.db.models.team import Department, Team, TeamMember
from app.repositories.audit_repo import AuditRepository
from app.repositories.team_repo import TeamRepository
from app.services.audit_service import AuditService
from app.services.auth_service import Principal


class TeamService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = TeamRepository(db)
        self.audit_service = AuditService(AuditRepository(db))

    def list_teams(self, actor: Principal):
        require_permissions(actor.permissions, {"attendance.read_team"})
        return self.repo.list()

    def list_departments(self, actor: Principal):
        require_permissions(actor.permissions, {"user.manage"})
        return self.repo.list_departments()

    def create_department(self, actor: Principal, payload) -> Department:
        require_permissions(actor.permissions, {"user.manage"})
        department = Department(**payload.model_dump())
        self.repo.add_department(department)
        self.audit_service.log_action(
            action="department.created",
            resource_type="department",
            resource_id=department.id,
            actor_user_id=actor.user.id,
            detail=department.name,
        )
        self.db.commit()
        return department

    def update_department(self, actor: Principal, department_id: str, payload) -> Department:
        require_permissions(actor.permissions, {"user.manage"})
        department = self.repo.get_department(department_id)
        if not department:
            raise NotFoundError("Department not found")
        for field, value in payload.model_dump(exclude_none=True).items():
            setattr(department, field, value)
        self.audit_service.log_action(
            action="department.updated",
            resource_type="department",
            resource_id=department.id,
            actor_user_id=actor.user.id,
        )
        self.db.commit()
        return department

    def create_team(self, actor: Principal, payload) -> Team:
        require_permissions(actor.permissions, {"user.manage"})
        team = Team(
            organization_id=payload.organization_id,
            department_id=payload.department_id,
            name=payload.name,
            manager_user_id=payload.manager_user_id,
        )
        self.repo.add(team)
        self.audit_service.log_action(
            action="team.created",
            resource_type="team",
            resource_id=team.id,
            actor_user_id=actor.user.id,
            detail=team.name,
        )
        self.db.commit()
        return team

    def update_team(self, actor: Principal, team_id: str, payload) -> Team:
        require_permissions(actor.permissions, {"user.manage"})
        team = self.repo.get(team_id)
        if not team:
            raise NotFoundError("Team not found")
        if payload.name is not None:
            team.name = payload.name
        if payload.manager_user_id is not None:
            team.manager_user_id = payload.manager_user_id
        self.audit_service.log_action(
            action="team.updated",
            resource_type="team",
            resource_id=team.id,
            actor_user_id=actor.user.id,
        )
        self.db.commit()
        return team

    def add_member(self, actor: Principal, team_id: str, user_id: str) -> TeamMember:
        require_permissions(actor.permissions, {"user.manage"})
        member = TeamMember(team_id=team_id, user_id=user_id)
        self.repo.add_member(member)
        self.audit_service.log_action(
            action="team.member_added",
            resource_type="team_member",
            resource_id=member.id,
            actor_user_id=actor.user.id,
            detail=f"{team_id}:{user_id}",
        )
        self.db.commit()
        return member
