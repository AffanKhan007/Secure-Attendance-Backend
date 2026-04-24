from fastapi import APIRouter

from app.api.deps import CurrentPrincipal, DatabaseSession
from app.core.permissions import require_permissions
from app.repositories.audit_repo import AuditRepository
from app.schemas.audit import AuditLogResponse, SecurityEventResponse
from app.schemas.auth import CurrentSessionResponse
from app.schemas.common import MessageResponse
from app.services.audit_service import AuditService
from app.services.auth_service import AuthService

router = APIRouter()


@router.get("/audit/logs", response_model=list[AuditLogResponse])
def audit_logs(principal: CurrentPrincipal, db: DatabaseSession):
    require_permissions(principal.permissions, {"audit.read"})
    return AuditService(AuditRepository(db)).list_audit_logs()


@router.get("/security/events", response_model=list[SecurityEventResponse])
def security_events(principal: CurrentPrincipal, db: DatabaseSession):
    require_permissions(principal.permissions, {"audit.read"})
    return AuditService(AuditRepository(db)).list_security_events()


@router.get("/sessions", response_model=list[CurrentSessionResponse])
def sessions(principal: CurrentPrincipal, db: DatabaseSession):
    require_permissions(principal.permissions, {"session.revoke"})
    return AuthService(db).get_sessions(principal)


@router.post("/sessions/{session_id}/revoke", response_model=MessageResponse)
def revoke_session(session_id: str, principal: CurrentPrincipal, db: DatabaseSession):
    AuthService(db).revoke_session(principal, session_id)
    return MessageResponse(message="Session revoked")
