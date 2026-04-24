from collections.abc import Generator

import fakeredis
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.security import hash_password
from app.db.base import Base
from app.db.bootstrap import seed_reference_data
from app.db.models.employee_profile import EmployeeProfile
from app.db.models.role import Role, UserRole
from app.db.models.team import Organization, Team, TeamMember
from app.db.models.user import User
from app.services.auth_service import AuthService, Principal


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    with SessionLocal() as session:
        seed_reference_data(session)
        yield session


@pytest.fixture
def redis_client():
    return fakeredis.FakeRedis(decode_responses=True)


def create_user(session: Session, *, email: str, employee_code: str, full_name: str, password: str = "Password123!") -> User:
    organization = session.scalar(select(Organization).where(Organization.code == "DEFAULT"))
    user = User(
        organization_id=organization.id,
        email=email,
        employee_code=employee_code,
        full_name=full_name,
        password_hash=hash_password(password),
    )
    session.add(user)
    session.flush()
    session.add(EmployeeProfile(user_id=user.id, work_mode="onsite"))
    session.commit()
    return user


def assign_role(session: Session, user: User, role_code: str) -> None:
    role = session.scalar(select(Role).where(Role.code == role_code))
    session.add(UserRole(user_id=user.id, role_id=role.id))
    session.commit()


def create_team(session: Session, *, name: str, manager: User, members: list[User]) -> Team:
    organization = session.scalar(select(Organization).where(Organization.code == "DEFAULT"))
    team = Team(organization_id=organization.id, name=name, manager_user_id=manager.id)
    session.add(team)
    session.flush()
    for member in members:
        session.add(TeamMember(team_id=team.id, user_id=member.id))
    session.commit()
    return team


def principal_for(session: Session, user: User) -> Principal:
    return AuthService(session).get_principal(user.id)


def admin_principal(session: Session) -> Principal:
    admin = session.scalar(select(User).where(User.email == "admin@klocky.local"))
    return principal_for(session, admin)
