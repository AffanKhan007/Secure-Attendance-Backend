from datetime import datetime

from app.schemas.common import ORMModel


class AuditLogResponse(ORMModel):
    id: str
    actor_user_id: str | None
    action: str
    resource_type: str
    resource_id: str | None
    detail: str | None
    request_id: str | None
    created_at: datetime


class SecurityEventResponse(ORMModel):
    id: str
    actor_user_id: str | None
    event_type: str
    severity: str
    detail: str | None
    ip_address: str | None
    created_at: datetime
