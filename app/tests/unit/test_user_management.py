from sqlalchemy import select

from app.db.models.user import User
from app.services.user_service import UserService
from app.tests.conftest import create_user, principal_for


def test_assigning_admin_role_enforces_mfa(db_session):
    actor = principal_for(db_session, db_session.scalar(select(User).where(User.email == "admin@klocky.local")))
    target = create_user(db_session, email="promoted@example.com", employee_code="EMP-010", full_name="Promoted User")
    updated = UserService(db_session).assign_roles(actor, target.id, ["admin"])
    assert updated.require_mfa is True
