from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, NotFoundError, ValidationError
from app.core.permissions import require_permissions
from app.core.security import now_utc
from app.db.models.attendance import AttendanceCorrection, AttendanceSession
from app.repositories.attendance_repo import AttendanceRepository
from app.repositories.audit_repo import AuditRepository
from app.services.attendance_service import AttendanceService
from app.services.audit_service import AuditService
from app.services.auth_service import Principal
from app.utils.enums import AttendanceCorrectionStatus


class CorrectionService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = AttendanceRepository(db)
        self.attendance_service = AttendanceService(db)
        self.audit_service = AuditService(AuditRepository(db))

    def create(self, actor: Principal, payload) -> AttendanceCorrection:
        require_permissions(actor.permissions, {"attendance.correct_self"})
        if payload.session_id:
            session = self.repo.get_session(payload.session_id)
            if not session or session.user_id != actor.user.id:
                raise ValidationError("Session not found for user")
        correction = AttendanceCorrection(user_id=actor.user.id, **payload.model_dump())
        self.repo.add_correction(correction)
        self.audit_service.log_action(
            action="attendance.correction_requested",
            resource_type="attendance_correction",
            resource_id=correction.id,
            actor_user_id=actor.user.id,
        )
        self.db.commit()
        return correction

    def list_me(self, actor: Principal):
        return self.repo.list_corrections_for_user(actor.user.id)

    def list_team(self, actor: Principal):
        require_permissions(actor.permissions, {"attendance.approve_team"})
        user_ids = actor.managed_team_ids and self.attendance_service._managed_user_ids(actor) or []
        return self.repo.list_corrections_for_users(user_ids)

    def review(self, actor: Principal, correction_id: str, approved: bool, note: str | None):
        require_permissions(actor.permissions, {"attendance.approve_team"})
        correction = self.repo.get_correction(correction_id)
        if not correction:
            raise NotFoundError("Correction not found")
        if correction.status != AttendanceCorrectionStatus.PENDING:
            raise ValidationError("Correction is already finalized")
        managed_user_ids = set(self.attendance_service._managed_user_ids(actor))
        if "attendance.read_all" not in actor.permissions and correction.user_id not in managed_user_ids:
            raise AuthorizationError("Cannot review this correction")
        correction.status = (
            AttendanceCorrectionStatus.APPROVED if approved else AttendanceCorrectionStatus.REJECTED
        )
        correction.reviewed_by_user_id = actor.user.id
        correction.reviewed_at = now_utc()
        correction.review_note = note
        if approved and correction.session_id:
            session = self.repo.get_session(correction.session_id)
            if not session:
                raise NotFoundError("Session not found")
            self._apply_correction_to_session(session, correction)
        self.audit_service.log_action(
            action="attendance.correction_approved" if approved else "attendance.correction_rejected",
            resource_type="attendance_correction",
            resource_id=correction.id,
            actor_user_id=actor.user.id,
        )
        self.db.commit()
        return correction

    def _apply_correction_to_session(self, session: AttendanceSession, correction: AttendanceCorrection) -> None:
        if correction.requested_start_at is not None:
            session.started_at = correction.requested_start_at
        if correction.requested_end_at is not None:
            session.ended_at = correction.requested_end_at
        self.attendance_service._recompute_summary(session.user_id, correction.target_date)
