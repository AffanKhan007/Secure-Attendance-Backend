from dataclasses import dataclass
from datetime import UTC, timedelta
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.constants import PREAUTH_TOKEN_TYPE
from app.core.exceptions import AuthenticationError, ValidationError
from app.core.permissions import require_permissions
from app.core.security import (
    build_access_token,
    build_preauth_token,
    decode_token,
    generate_opaque_token,
    hash_opaque_token,
    hash_password,
    now_utc,
    verify_password,
)
from app.db.models.session_token import LoginAttempt, PasswordResetToken, RefreshSession
from app.db.models.user import User
from app.repositories.audit_repo import AuditRepository
from app.repositories.auth_repo import AuthRepository
from app.repositories.identity_repo import IdentityProviderRepository
from app.repositories.mfa_repo import MFARepository
from app.repositories.user_repo import UserRepository
from app.services.audit_service import AuditService
from app.services.identity_provider_service import IdentityProviderService
from app.services.mfa_service import MFAService
from app.utils.enums import RefreshSessionStatus


@dataclass
class Principal:
    user: User
    permissions: list[str]
    roles: list[str]
    managed_team_ids: list[str]
    session_id: str | None = None


class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.auth_repo = AuthRepository(db)
        self.user_repo = UserRepository(db)
        self.audit_service = AuditService(repo=AuditRepository(db))
        self.identity_provider_service = IdentityProviderService(
            identity_repo=IdentityProviderRepository(db),
            auth_repo=self.auth_repo,
        )
        self.mfa_service = MFAService(repo=MFARepository(db))

    def login(self, *, email: str, password: str, ip_address: str | None, user_agent: str | None):
        try:
            user = self.identity_provider_service.local_provider().authenticate(username=email, password=password)
        except AuthenticationError as exc:
            self.auth_repo.add_login_attempt(
                LoginAttempt(username=email, success=False, ip_address=ip_address, detail=str(exc.detail))
            )
            self.audit_service.log_security_event(
                event_type="login_failed",
                actor_user_id=None,
                detail=f"Failed login for {email}",
                severity="warning",
                ip_address=ip_address,
            )
            self.db.commit()
            raise

        self.auth_repo.add_login_attempt(LoginAttempt(username=email, success=True, ip_address=ip_address, detail="password_verified"))
        permissions = self.user_repo.get_permissions(user.id)
        roles = self.user_repo.get_roles(user.id)
        should_require_mfa = user.require_mfa or "admin" in roles
        if should_require_mfa:
            if "admin" in roles and not user.require_mfa:
                user.require_mfa = True
            if not self.mfa_service.get_status(user)[0]:
                self.audit_service.log_security_event(
                    event_type="mfa_enrollment_required",
                    actor_user_id=user.id,
                    detail="User must enroll MFA before session issuance",
                    severity="warning",
                    ip_address=ip_address,
                )
                self.db.commit()
                return {
                    "status": "mfa_enrollment_required",
                    "mfa_token": build_preauth_token(user.id, "mfa_setup"),
                    "mfa_enrollment_required": True,
                }
            challenge = self.mfa_service.create_challenge(user)
            self.audit_service.log_security_event(
                event_type="mfa_challenge_created",
                actor_user_id=user.id,
                detail=challenge.id,
                ip_address=ip_address,
            )
            self.db.commit()
            return {
                "status": "mfa_required",
                "mfa_token": build_preauth_token(user.id, "mfa_verify", challenge.id),
                "mfa_enrollment_required": False,
            }

        tokens = self._issue_tokens(user=user, permissions=permissions, ip_address=ip_address, user_agent=user_agent)
        self.audit_service.log_security_event(
            event_type="login_success",
            actor_user_id=user.id,
            detail="Session issued without MFA",
            ip_address=ip_address,
        )
        self.db.commit()
        return {"status": "authenticated", **tokens}

    def verify_mfa(self, *, mfa_token: str, code: str, ip_address: str | None, user_agent: str | None):
        claims = decode_token(mfa_token)
        if claims.get("typ") != PREAUTH_TOKEN_TYPE or claims.get("purpose") != "mfa_verify":
            raise AuthenticationError("Invalid MFA token")
        user = self._get_user_or_fail(claims["sub"])
        challenge = self.mfa_service.verify_challenge(claims["challenge_id"], code)
        permissions = self.user_repo.get_permissions(user.id)
        tokens = self._issue_tokens(user=user, permissions=permissions, ip_address=ip_address, user_agent=user_agent)
        self.audit_service.log_security_event(
            event_type="mfa_verify_success",
            actor_user_id=user.id,
            detail=challenge.id,
            ip_address=ip_address,
        )
        self.db.commit()
        return tokens

    def complete_mfa_enrollment(self, *, mfa_token: str, code: str, ip_address: str | None, user_agent: str | None):
        claims = decode_token(mfa_token)
        if claims.get("typ") != PREAUTH_TOKEN_TYPE or claims.get("purpose") != "mfa_setup":
            raise AuthenticationError("Invalid enrollment token")
        user = self._get_user_or_fail(claims["sub"])
        self.mfa_service.confirm_setup(user, code)
        permissions = self.user_repo.get_permissions(user.id)
        tokens = self._issue_tokens(user=user, permissions=permissions, ip_address=ip_address, user_agent=user_agent)
        self.audit_service.log_security_event(
            event_type="mfa_enrollment_completed",
            actor_user_id=user.id,
            detail="TOTP enabled",
            ip_address=ip_address,
        )
        self.db.commit()
        return tokens

    def refresh(self, *, refresh_token: str, ip_address: str | None, user_agent: str | None):
        token_hash = hash_opaque_token(refresh_token)
        session = self.auth_repo.get_refresh_session_by_hash(token_hash)
        if not session:
            raise AuthenticationError("Invalid refresh token")
        now = now_utc()
        expires_at = session.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        if session.status != RefreshSessionStatus.ACTIVE or session.revoked_at is not None or expires_at <= now:
            self.auth_repo.revoke_family(session.family_id, now, RefreshSessionStatus.REUSE_DETECTED)
            self.audit_service.log_security_event(
                event_type="refresh_reuse_detected",
                actor_user_id=session.user_id,
                detail=session.id,
                severity="warning",
                ip_address=ip_address,
            )
            self.db.commit()
            raise AuthenticationError("Refresh token is no longer valid")

        user = self._get_user_or_fail(session.user_id)
        permissions = self.user_repo.get_permissions(user.id)
        session.status = RefreshSessionStatus.ROTATED
        session.revoked_at = now
        tokens = self._issue_tokens(
            user=user,
            permissions=permissions,
            ip_address=ip_address,
            user_agent=user_agent,
            family_id=session.family_id,
            parent_session_id=session.id,
        )
        self.audit_service.log_security_event(
            event_type="refresh_rotated",
            actor_user_id=user.id,
            detail=session.id,
            ip_address=ip_address,
        )
        self.db.commit()
        return tokens

    def logout(self, principal: Principal, session_id: str) -> None:
        session = self.auth_repo.get_refresh_session(session_id)
        if not session or session.user_id != principal.user.id:
            raise AuthenticationError("Session not found")
        session.status = RefreshSessionStatus.REVOKED
        session.revoked_at = now_utc()
        self.audit_service.log_security_event(
            event_type="logout",
            actor_user_id=principal.user.id,
            detail=session.id,
        )
        self.db.commit()

    def logout_all(self, principal: Principal) -> None:
        revoked_at = now_utc()
        for session in self.auth_repo.get_active_sessions_for_user(principal.user.id):
            session.status = RefreshSessionStatus.REVOKED
            session.revoked_at = revoked_at
        self.audit_service.log_security_event(
            event_type="logout_all",
            actor_user_id=principal.user.id,
            detail="All sessions revoked",
        )
        self.db.commit()

    def change_password(self, principal: Principal, current_password: str, new_password: str) -> None:
        if not principal.user.password_hash or not verify_password(current_password, principal.user.password_hash):
            raise AuthenticationError("Current password is incorrect")
        principal.user.password_hash = hash_password(new_password)
        principal.user.must_change_password = False
        self.audit_service.log_security_event(
            event_type="password_changed",
            actor_user_id=principal.user.id,
            detail="Password changed",
        )
        self.db.commit()

    def request_password_reset(self, *, email: str, ip_address: str | None) -> str | None:
        user = self.auth_repo.get_user_by_email(email)
        if not user:
            self.audit_service.log_security_event(
                event_type="password_reset_requested_unknown_email",
                actor_user_id=None,
                detail=email,
                severity="warning",
                ip_address=ip_address,
            )
            self.db.commit()
            return None
        raw_token = generate_opaque_token()
        reset_token = PasswordResetToken(
            user_id=user.id,
            token_hash=hash_opaque_token(raw_token),
            expires_at=now_utc() + timedelta(minutes=settings.password_reset_ttl_minutes),
        )
        self.auth_repo.add_password_reset_token(reset_token)
        self.audit_service.log_security_event(
            event_type="password_reset_requested",
            actor_user_id=user.id,
            detail=reset_token.id,
            ip_address=ip_address,
        )
        self.db.commit()
        return raw_token

    def reset_password(self, *, token: str, new_password: str, ip_address: str | None) -> None:
        token_record = self.auth_repo.get_password_reset_token(hash_opaque_token(token))
        if not token_record:
            raise AuthenticationError("Invalid password reset token")
        expires_at = token_record.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        if token_record.used_at is not None or expires_at <= now_utc():
            raise AuthenticationError("Password reset token is no longer valid")
        user = self._get_user_or_fail(token_record.user_id)
        user.password_hash = hash_password(new_password)
        user.must_change_password = False
        token_record.used_at = now_utc()
        for session in self.auth_repo.get_active_sessions_for_user(user.id):
            session.status = RefreshSessionStatus.REVOKED
            session.revoked_at = now_utc()
        self.audit_service.log_security_event(
            event_type="password_reset_completed",
            actor_user_id=user.id,
            detail=token_record.id,
            ip_address=ip_address,
        )
        self.db.commit()

    def get_me(self, principal: Principal) -> dict:
        return {
            "id": principal.user.id,
            "email": principal.user.email,
            "employee_code": principal.user.employee_code,
            "full_name": principal.user.full_name,
            "is_active": principal.user.is_active,
            "require_mfa": principal.user.require_mfa,
            "permissions": principal.permissions,
        }

    def get_sessions(self, principal: Principal):
        return self.auth_repo.get_active_sessions_for_user(principal.user.id)

    def revoke_session(self, principal: Principal, session_id: str) -> None:
        require_permissions(principal.permissions, {"session.revoke"})
        session = self.auth_repo.get_refresh_session(session_id)
        if not session:
            raise ValidationError("Session not found")
        session.status = RefreshSessionStatus.REVOKED
        session.revoked_at = now_utc()
        self.audit_service.log_security_event(
            event_type="session_revoked",
            actor_user_id=principal.user.id,
            detail=session.id,
        )
        self.db.commit()

    def get_principal(self, user_id: str, session_id: str | None = None) -> Principal:
        user = self._get_user_or_fail(user_id)
        return Principal(
            user=user,
            permissions=self.user_repo.get_permissions(user.id),
            roles=self.user_repo.get_roles(user.id),
            managed_team_ids=self.user_repo.get_managed_team_ids(user.id),
            session_id=session_id,
        )

    def _get_user_or_fail(self, user_id: str) -> User:
        user = self.user_repo.get(user_id)
        if not user or not user.is_active:
            raise AuthenticationError("User is unavailable")
        return user

    def _issue_tokens(
        self,
        *,
        user: User,
        permissions: list[str],
        ip_address: str | None,
        user_agent: str | None,
        family_id: str | None = None,
        parent_session_id: str | None = None,
    ) -> dict:
        refresh_token = generate_opaque_token()
        session_id = str(uuid4())
        session = RefreshSession(
            id=session_id,
            user_id=user.id,
            family_id=family_id or str(uuid4()),
            parent_session_id=parent_session_id,
            token_hash=hash_opaque_token(refresh_token),
            user_agent=user_agent,
            ip_address=ip_address,
            expires_at=now_utc() + timedelta(days=settings.refresh_token_ttl_days),
            status=RefreshSessionStatus.ACTIVE,
        )
        self.auth_repo.add_refresh_session(session)
        access_token = build_access_token(user.id, session.id, permissions)
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": settings.access_token_ttl_minutes * 60,
        }
