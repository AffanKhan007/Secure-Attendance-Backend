from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text

from app.core.exceptions import AuthorizationError, ConflictError
from app.schemas.correction import CorrectionCreateRequest
from app.schemas.leave import LeaveRequestCreate
from app.services.attendance_service import AttendanceService
from app.services.correction_service import CorrectionService
from app.services.leave_service import LeaveService
from app.tests.conftest import assign_role, create_team, create_user, principal_for


def test_clock_in_break_clock_out_flow(db_session):
    user = create_user(db_session, email="employee2@example.com", employee_code="EMP-002", full_name="Employee Two")
    assign_role(db_session, user, "employee")
    principal = principal_for(db_session, user)
    service = AttendanceService(db_session)
    start = datetime(2026, 4, 24, 9, 0, tzinfo=UTC)
    session = service.clock_in(principal, start, "onsite")
    service.break_start(principal, start + timedelta(hours=2))
    service.break_end(principal, start + timedelta(hours=2, minutes=30))
    session = service.clock_out(principal, start + timedelta(hours=8), "onsite")
    history = service.get_history(principal)
    assert session.ended_at is not None
    assert history["summaries"][0].worked_seconds == 27000


def test_clock_out_without_open_session_is_rejected(db_session):
    user = create_user(db_session, email="employee3@example.com", employee_code="EMP-003", full_name="Employee Three")
    assign_role(db_session, user, "employee")
    principal = principal_for(db_session, user)
    with pytest.raises(ConflictError):
        AttendanceService(db_session).clock_out(principal, datetime.now(UTC), "onsite")


def test_employee_cannot_read_other_employee_attendance(db_session):
    user_a = create_user(db_session, email="employee4@example.com", employee_code="EMP-004", full_name="Employee Four")
    user_b = create_user(db_session, email="employee5@example.com", employee_code="EMP-005", full_name="Employee Five")
    assign_role(db_session, user_a, "employee")
    assign_role(db_session, user_b, "employee")
    principal = principal_for(db_session, user_a)
    with pytest.raises(AuthorizationError):
        AttendanceService(db_session).get_user_history(principal, user_b.id)


def test_manager_cannot_access_other_team_member(db_session):
    manager = create_user(db_session, email="manager1@example.com", employee_code="MGR-001", full_name="Manager One")
    outsider = create_user(db_session, email="employee6@example.com", employee_code="EMP-006", full_name="Employee Six")
    insider = create_user(db_session, email="employee7@example.com", employee_code="EMP-007", full_name="Employee Seven")
    assign_role(db_session, manager, "manager")
    assign_role(db_session, outsider, "employee")
    assign_role(db_session, insider, "employee")
    create_team(db_session, name="Alpha", manager=manager, members=[insider])
    principal = principal_for(db_session, manager)
    service = AttendanceService(db_session)
    assert service.get_user_history(principal, insider.id)
    with pytest.raises(AuthorizationError):
        service.get_user_history(principal, outsider.id)


def test_correction_approval_updates_session(db_session):
    manager = create_user(db_session, email="manager2@example.com", employee_code="MGR-002", full_name="Manager Two")
    employee = create_user(db_session, email="employee8@example.com", employee_code="EMP-008", full_name="Employee Eight")
    assign_role(db_session, manager, "manager")
    assign_role(db_session, employee, "employee")
    create_team(db_session, name="Beta", manager=manager, members=[employee])
    attendance = AttendanceService(db_session)
    employee_principal = principal_for(db_session, employee)
    manager_principal = principal_for(db_session, manager)
    start = datetime(2026, 4, 24, 9, 15, tzinfo=UTC)
    session = attendance.clock_in(employee_principal, start, "remote")
    attendance.clock_out(employee_principal, start + timedelta(hours=8), "remote")
    correction = CorrectionService(db_session).create(
        employee_principal,
        CorrectionCreateRequest(
            session_id=session.id,
            target_date=start.date(),
            requested_start_at=start - timedelta(minutes=15),
            requested_end_at=start + timedelta(hours=8),
            reason="Missed the exact start time",
        ),
    )
    reviewed = CorrectionService(db_session).review(manager_principal, correction.id, True, "Approved")
    assert reviewed.status == "approved"
    updated = attendance.repo.get_session(session.id)
    assert updated.started_at.hour == 9


def test_leave_approval_flow(db_session):
    manager = create_user(db_session, email="manager3@example.com", employee_code="MGR-003", full_name="Manager Three")
    employee = create_user(db_session, email="employee9@example.com", employee_code="EMP-009", full_name="Employee Nine")
    assign_role(db_session, manager, "manager")
    assign_role(db_session, employee, "employee")
    create_team(db_session, name="Gamma", manager=manager, members=[employee])
    leave_service = LeaveService(db_session)
    employee_principal = principal_for(db_session, employee)
    manager_principal = principal_for(db_session, manager)
    leave_type_id = db_session.execute(text("SELECT id FROM leave_types LIMIT 1")).scalar_one()
    leave = leave_service.create(
        employee_principal,
        LeaveRequestCreate(
            leave_type_id=leave_type_id,
            start_date=datetime(2026, 4, 25, tzinfo=UTC).date(),
            end_date=datetime(2026, 4, 25, tzinfo=UTC).date(),
            reason="Scheduled appointment",
        ),
    )
    reviewed = leave_service.review(manager_principal, leave.id, True, "Approved")
    assert reviewed.status == "approved"
