from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.attendance import (
    AttendanceCorrection,
    AttendanceDailySummary,
    AttendanceEvent,
    AttendanceSession,
    OvertimeRequest,
)


class AttendanceRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_open_session(self, user_id: str) -> AttendanceSession | None:
        stmt = select(AttendanceSession).where(AttendanceSession.user_id == user_id, AttendanceSession.ended_at.is_(None))
        return self.db.scalar(stmt)

    def add_event(self, event: AttendanceEvent) -> AttendanceEvent:
        self.db.add(event)
        self.db.flush()
        return event

    def add_session(self, session: AttendanceSession) -> AttendanceSession:
        self.db.add(session)
        self.db.flush()
        return session

    def list_sessions(self, user_id: str) -> list[AttendanceSession]:
        return list(
            self.db.scalars(
                select(AttendanceSession).where(AttendanceSession.user_id == user_id).order_by(AttendanceSession.started_at.desc())
            ).all()
        )

    def get_session(self, session_id: str) -> AttendanceSession | None:
        return self.db.get(AttendanceSession, session_id)

    def get_or_create_summary(self, user_id: str, summary_date: date) -> AttendanceDailySummary:
        stmt = select(AttendanceDailySummary).where(
            AttendanceDailySummary.user_id == user_id,
            AttendanceDailySummary.summary_date == summary_date,
        )
        summary = self.db.scalar(stmt)
        if summary:
            return summary
        summary = AttendanceDailySummary(user_id=user_id, summary_date=summary_date)
        self.db.add(summary)
        self.db.flush()
        return summary

    def list_summaries(self, user_id: str) -> list[AttendanceDailySummary]:
        stmt = select(AttendanceDailySummary).where(AttendanceDailySummary.user_id == user_id).order_by(
            AttendanceDailySummary.summary_date.desc()
        )
        return list(self.db.scalars(stmt).all())

    def add_correction(self, correction: AttendanceCorrection) -> AttendanceCorrection:
        self.db.add(correction)
        self.db.flush()
        return correction

    def get_correction(self, correction_id: str) -> AttendanceCorrection | None:
        return self.db.get(AttendanceCorrection, correction_id)

    def list_corrections_for_user(self, user_id: str) -> list[AttendanceCorrection]:
        stmt = select(AttendanceCorrection).where(AttendanceCorrection.user_id == user_id).order_by(
            AttendanceCorrection.created_at.desc()
        )
        return list(self.db.scalars(stmt).all())

    def list_corrections_for_users(self, user_ids: list[str]) -> list[AttendanceCorrection]:
        if not user_ids:
            return []
        stmt = select(AttendanceCorrection).where(AttendanceCorrection.user_id.in_(user_ids)).order_by(
            AttendanceCorrection.created_at.desc()
        )
        return list(self.db.scalars(stmt).all())

    def get_summary(self, summary_id: str) -> AttendanceDailySummary | None:
        return self.db.get(AttendanceDailySummary, summary_id)

    def add_overtime_request(self, request: OvertimeRequest) -> OvertimeRequest:
        self.db.add(request)
        self.db.flush()
        return request

    def get_overtime_request(self, overtime_id: str) -> OvertimeRequest | None:
        return self.db.get(OvertimeRequest, overtime_id)

    def list_overtime_for_user(self, user_id: str) -> list[OvertimeRequest]:
        stmt = select(OvertimeRequest).where(OvertimeRequest.user_id == user_id).order_by(
            OvertimeRequest.created_at.desc()
        )
        return list(self.db.scalars(stmt).all())

    def list_overtime_for_users(self, user_ids: list[str]) -> list[OvertimeRequest]:
        if not user_ids:
            return []
        stmt = select(OvertimeRequest).where(OvertimeRequest.user_id.in_(user_ids)).order_by(
            OvertimeRequest.created_at.desc()
        )
        return list(self.db.scalars(stmt).all())
