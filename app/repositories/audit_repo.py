from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.audit import AuditLog, SecurityEvent


class AuditRepository:
    def __init__(self, db: Session):
        self.db = db

    def add_audit_log(self, audit_log: AuditLog) -> AuditLog:
        self.db.add(audit_log)
        self.db.flush()
        return audit_log

    def add_security_event(self, security_event: SecurityEvent) -> SecurityEvent:
        self.db.add(security_event)
        self.db.flush()
        return security_event

    def list_audit_logs(self) -> list[AuditLog]:
        return list(self.db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc())).all())

    def list_security_events(self) -> list[SecurityEvent]:
        return list(self.db.scalars(select(SecurityEvent).order_by(SecurityEvent.created_at.desc())).all())
