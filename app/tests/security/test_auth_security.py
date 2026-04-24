import pyotp
import pytest
from pydantic import ValidationError as PydanticValidationError

from app.core.exceptions import AuthenticationError, AuthorizationError
from app.core.rate_limit import RateLimiter
from app.db.models.user import User
from app.schemas.user import UserCreateRequest
from app.services.auth_service import AuthService
from app.services.mfa_service import MFAService
from app.tests.conftest import assign_role, create_user


def test_admin_login_requires_mfa_enrollment(db_session):
    service = AuthService(db_session)
    result = service.login(
        email="admin@klocky.local",
        password="ChangeMe123!",
        ip_address="127.0.0.1",
        user_agent="pytest",
    )
    assert result["status"] == "mfa_enrollment_required"
    assert result["mfa_token"]


def test_mfa_enrollment_and_login_completion(db_session):
    service = AuthService(db_session)
    admin = db_session.query(User).filter_by(email="admin@klocky.local").one()
    initial = service.login(email=admin.email, password="ChangeMe123!", ip_address=None, user_agent=None)
    mfa_service = MFAService(service.mfa_service.repo)
    _, secret, _ = mfa_service.begin_setup(admin)
    code = pyotp.TOTP(secret).now()
    tokens = service.complete_mfa_enrollment(
        mfa_token=initial["mfa_token"],
        code=code,
        ip_address="127.0.0.1",
        user_agent="pytest",
    )
    assert tokens["access_token"]
    assert tokens["refresh_token"]


def test_refresh_rotation_and_reuse_detection(db_session):
    user = create_user(db_session, email="employee1@example.com", employee_code="EMP-001", full_name="Employee One")
    assign_role(db_session, user, "employee")
    service = AuthService(db_session)
    login = service.login(email=user.email, password="Password123!", ip_address=None, user_agent=None)
    refresh_token = login["refresh_token"]
    rotated = service.refresh(refresh_token=refresh_token, ip_address=None, user_agent=None)
    assert rotated["refresh_token"] != refresh_token
    with pytest.raises(AuthenticationError):
        service.refresh(refresh_token=refresh_token, ip_address=None, user_agent=None)


def test_rate_limiter_blocks_after_threshold(redis_client):
    limiter = RateLimiter(redis_client)
    for _ in range(5):
        limiter.hit("login:test", 5, 60)
    with pytest.raises(AuthorizationError):
        limiter.hit("login:test", 5, 60)


def test_protected_fields_are_rejected():
    with pytest.raises(PydanticValidationError):
        UserCreateRequest(
            email="user@example.com",
            employee_code="EMP-999",
            full_name="Protected Fields",
            password="Password123!",
            organization_id="org-1",
            role="admin",
        )
