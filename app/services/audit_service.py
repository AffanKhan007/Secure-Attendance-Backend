from app.db.models.audit import AuditLog, SecurityEvent
from app.repositories.audit_repo import AuditRepository


class AuditService:
    def __init__(self, repo: AuditRepository):
        self.repo = repo

    def log_action(
        self,
        *,
        action: str,
        resource_type: str,
        resource_id: str | None,
        actor_user_id: str | None,
        detail: str | None = None,
        request_id: str | None = None,
    ) -> AuditLog:
        record = AuditLog(
            actor_user_id=actor_user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            detail=detail,
            request_id=request_id,
        )
        return self.repo.add_audit_log(record)

    def log_security_event(
        self,
        *,
        event_type: str,
        actor_user_id: str | None,
        detail: str | None = None,
        severity: str = "info",
        ip_address: str | None = None,
    ) -> SecurityEvent:
        record = SecurityEvent(
            actor_user_id=actor_user_id,
            event_type=event_type,
            severity=severity,
            detail=detail,
            ip_address=ip_address,
        )
        return self.repo.add_security_event(record)

    def list_audit_logs(self):
        return self.repo.list_audit_logs()

    def list_security_events(self):
        return self.repo.list_security_events()
