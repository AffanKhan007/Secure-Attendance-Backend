from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.team import Department, Team, TeamMember


class TeamRepository:
    def __init__(self, db: Session):
        self.db = db

    def list(self) -> list[Team]:
        return list(self.db.scalars(select(Team).order_by(Team.name)).all())

    def list_departments(self) -> list[Department]:
        return list(self.db.scalars(select(Department).order_by(Department.name)).all())

    def get_department(self, department_id: str) -> Department | None:
        return self.db.get(Department, department_id)

    def get(self, team_id: str) -> Team | None:
        return self.db.get(Team, team_id)

    def add(self, team: Team) -> Team:
        self.db.add(team)
        self.db.flush()
        return team

    def add_department(self, department: Department) -> Department:
        self.db.add(department)
        self.db.flush()
        return department

    def add_member(self, member: TeamMember) -> TeamMember:
        self.db.add(member)
        self.db.flush()
        return member

    def get_team_for_user(self, user_id: str) -> Team | None:
        stmt = select(Team).join(TeamMember, TeamMember.team_id == Team.id).where(TeamMember.user_id == user_id)
        return self.db.scalar(stmt)

    def get_user_ids_for_team(self, team_id: str) -> list[str]:
        return list(self.db.scalars(select(TeamMember.user_id).where(TeamMember.team_id == team_id)).all())
