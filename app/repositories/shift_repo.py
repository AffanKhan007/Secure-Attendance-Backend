from __future__ import annotations

from datetime import date

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db.models.shift import AttendancePolicy, Shift, ShiftAssignment


class ShiftRepository:
    def __init__(self, db: Session):
        self.db = db

    def list(self) -> list[Shift]:
        return list(self.db.scalars(select(Shift).order_by(Shift.name)).all())

    def get(self, shift_id: str) -> Shift | None:
        return self.db.get(Shift, shift_id)

    def add(self, shift: Shift) -> Shift:
        self.db.add(shift)
        self.db.flush()
        return shift

    def add_assignment(self, assignment: ShiftAssignment) -> ShiftAssignment:
        self.db.add(assignment)
        self.db.flush()
        return assignment

    def list_policies(self, organization_id: str | None = None) -> list[AttendancePolicy]:
        stmt = select(AttendancePolicy).order_by(AttendancePolicy.created_at.desc())
        if organization_id:
            stmt = stmt.where(AttendancePolicy.organization_id == organization_id)
        return list(self.db.scalars(stmt).all())

    def get_policy(self, policy_id: str) -> AttendancePolicy | None:
        return self.db.get(AttendancePolicy, policy_id)

    def get_default_policy(self, organization_id: str) -> AttendancePolicy | None:
        stmt = select(AttendancePolicy).where(
            AttendancePolicy.organization_id == organization_id,
            AttendancePolicy.is_default.is_(True),
        )
        return self.db.scalar(stmt)

    def add_policy(self, policy: AttendancePolicy) -> AttendancePolicy:
        self.db.add(policy)
        self.db.flush()
        return policy

    def get_assignment_for_date(self, user_id: str, target_date: date) -> ShiftAssignment | None:
        stmt = select(ShiftAssignment).where(
            ShiftAssignment.user_id == user_id,
            ShiftAssignment.effective_from <= target_date,
            or_(ShiftAssignment.effective_to.is_(None), ShiftAssignment.effective_to >= target_date),
        )
        return self.db.scalar(stmt)
