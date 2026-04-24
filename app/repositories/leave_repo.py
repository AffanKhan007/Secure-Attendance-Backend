from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.leave import Holiday, LeaveRequest, LeaveType


class LeaveRepository:
    def __init__(self, db: Session):
        self.db = db

    def add_request(self, request: LeaveRequest) -> LeaveRequest:
        self.db.add(request)
        self.db.flush()
        return request

    def list_for_user(self, user_id: str) -> list[LeaveRequest]:
        return list(
            self.db.scalars(select(LeaveRequest).where(LeaveRequest.user_id == user_id).order_by(LeaveRequest.created_at.desc())).all()
        )

    def list_for_users(self, user_ids: list[str]) -> list[LeaveRequest]:
        if not user_ids:
            return []
        stmt = select(LeaveRequest).where(LeaveRequest.user_id.in_(user_ids)).order_by(LeaveRequest.created_at.desc())
        return list(self.db.scalars(stmt).all())

    def get(self, leave_id: str) -> LeaveRequest | None:
        return self.db.get(LeaveRequest, leave_id)

    def get_type(self, leave_type_id: str) -> LeaveType | None:
        return self.db.get(LeaveType, leave_type_id)

    def is_holiday(self, organization_id: str, holiday_date) -> Holiday | None:
        stmt = select(Holiday).where(Holiday.organization_id == organization_id, Holiday.holiday_date == holiday_date)
        return self.db.scalar(stmt)

    def list_holidays(self, organization_id: str | None = None) -> list[Holiday]:
        stmt = select(Holiday).order_by(Holiday.holiday_date.desc())
        if organization_id:
            stmt = stmt.where(Holiday.organization_id == organization_id)
        return list(self.db.scalars(stmt).all())

    def add_holiday(self, holiday: Holiday) -> Holiday:
        self.db.add(holiday)
        self.db.flush()
        return holiday

    def get_holiday(self, holiday_id: str) -> Holiday | None:
        return self.db.get(Holiday, holiday_id)
