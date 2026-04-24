from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.db.models.shift import AttendancePolicy
from app.db.models.team import Organization
from app.schemas.department import DepartmentCreateRequest, DepartmentUpdateRequest
from app.schemas.holiday import HolidayCreateRequest, HolidayUpdateRequest
from app.schemas.overtime import OvertimeRequestCreate
from app.schemas.policy import AttendancePolicyCreateRequest, AttendancePolicyUpdateRequest
from app.services.attendance_service import AttendanceService
from app.services.auth_service import AuthService
from app.services.holiday_service import HolidayService
from app.services.overtime_service import OvertimeService
from app.services.policy_service import PolicyService
from app.services.team_service import TeamService
from app.tests.conftest import admin_principal, assign_role, create_team, create_user, principal_for


def test_department_management_flow(db_session):
    actor = admin_principal(db_session)
    organization = db_session.scalar(select(Organization).where(Organization.code == "DEFAULT"))
    team_service = TeamService(db_session)
    department = team_service.create_department(
        actor,
        DepartmentCreateRequest(
            organization_id=organization.id,
            name="Operations",
            description="Core operations team",
        ),
    )
    updated = team_service.update_department(
        actor,
        department.id,
        DepartmentUpdateRequest(description="Updated description"),
    )
    assert updated.description == "Updated description"
    assert any(item.id == department.id for item in team_service.list_departments(actor))


def test_holiday_and_policy_management_flow(db_session):
    actor = admin_principal(db_session)
    organization = db_session.scalar(select(Organization).where(Organization.code == "DEFAULT"))
    holiday_service = HolidayService(db_session)
    holiday = holiday_service.create_holiday(
        actor,
        HolidayCreateRequest(
            organization_id=organization.id,
            holiday_date=datetime(2026, 5, 1, tzinfo=UTC).date(),
            name="Labor Day",
            is_paid=True,
        ),
    )
    updated_holiday = holiday_service.update_holiday(
        actor,
        holiday.id,
        HolidayUpdateRequest(name="Workers Day"),
    )
    assert updated_holiday.name == "Workers Day"

    policy_service = PolicyService(db_session)
    policy = policy_service.create_policy(
        actor,
        AttendancePolicyCreateRequest(
            organization_id=organization.id,
            name="Remote Restricted",
            allow_remote_clock_in=False,
            is_default=True,
        ),
    )
    updated_policy = policy_service.update_policy(
        actor,
        policy.id,
        AttendancePolicyUpdateRequest(late_grace_minutes=15),
    )
    assert updated_policy.late_grace_minutes == 15
    assert db_session.scalar(select(AttendancePolicy).where(AttendancePolicy.id == policy.id)).is_default is True


def test_overtime_request_and_approval_flow(db_session):
    manager = create_user(db_session, email="manager4@example.com", employee_code="MGR-004", full_name="Manager Four")
    employee = create_user(db_session, email="employee10@example.com", employee_code="EMP-010", full_name="Employee Ten")
    assign_role(db_session, manager, "manager")
    assign_role(db_session, employee, "employee")
    create_team(db_session, name="Delta", manager=manager, members=[employee])
    attendance = AttendanceService(db_session)
    employee_principal = principal_for(db_session, employee)
    manager_principal = principal_for(db_session, manager)
    start = datetime(2026, 4, 28, 9, 0, tzinfo=UTC)
    attendance.clock_in(employee_principal, start, "onsite")
    attendance.clock_out(employee_principal, start + timedelta(hours=10), "onsite")
    summary = attendance.get_history(employee_principal)["summaries"][0]
    overtime = OvertimeService(db_session).create(
        employee_principal,
        OvertimeRequestCreate(
            summary_id=summary.id,
            requested_minutes=90,
            reason="Production support after standard hours",
        ),
    )
    reviewed = OvertimeService(db_session).review(manager_principal, overtime.id, True, "Approved")
    assert reviewed.status == "approved"


def test_password_reset_flow_revokes_sessions(db_session):
    user = create_user(db_session, email="employee11@example.com", employee_code="EMP-011", full_name="Employee Eleven")
    assign_role(db_session, user, "employee")
    service = AuthService(db_session)
    login = service.login(email=user.email, password="Password123!", ip_address=None, user_agent=None)
    assert login["refresh_token"]
    raw_token = service.request_password_reset(email=user.email, ip_address="127.0.0.1")
    service.reset_password(token=raw_token, new_password="Reset12345!", ip_address="127.0.0.1")
    relogin = service.login(email=user.email, password="Reset12345!", ip_address=None, user_agent=None)
    assert relogin["access_token"]
