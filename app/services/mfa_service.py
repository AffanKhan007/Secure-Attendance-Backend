from datetime import timedelta

import pyotp

from app.core.config import settings
from app.core.constants import TOTP_MFA_METHOD
from app.core.exceptions import AuthenticationError, ConflictError, ValidationError
from app.core.security import decrypt_secret, encrypt_secret, now_utc
from app.db.models.user import User
from app.db.models.user_mfa import MFAChallenge, UserMFAMethod
from app.repositories.mfa_repo import MFARepository


class MFAService:
    def __init__(self, repo: MFARepository):
        self.repo = repo

    def get_status(self, user: User) -> tuple[bool, str | None]:
        method = self.repo.get_active_method(user.id)
        return (method is not None, method.method_type if method else None)

    def begin_setup(self, user: User) -> tuple[UserMFAMethod, str, str]:
        existing = self.repo.get_any_method(user.id)
        if existing and existing.is_verified and existing.disabled_at is None:
            raise ConflictError("MFA is already enabled")
        secret = pyotp.random_base32()
        method = existing or UserMFAMethod(user_id=user.id, method_type=TOTP_MFA_METHOD, secret_encrypted=encrypt_secret(secret))
        method.secret_encrypted = encrypt_secret(secret)
        method.is_verified = False
        method.disabled_at = None
        if not existing:
            self.repo.add_method(method)
        uri = pyotp.TOTP(secret).provisioning_uri(name=user.email, issuer_name=settings.app_name)
        return method, secret, uri

    def confirm_setup(self, user: User, code: str) -> UserMFAMethod:
        method = self.repo.get_any_method(user.id)
        if not method:
            raise ValidationError("No MFA setup in progress")
        totp = pyotp.TOTP(decrypt_secret(method.secret_encrypted))
        if not totp.verify(code, valid_window=1):
            raise AuthenticationError("Invalid MFA code")
        method.is_verified = True
        method.disabled_at = None
        return method

    def create_challenge(self, user: User) -> MFAChallenge:
        method = self.repo.get_active_method(user.id)
        if not method:
            raise ValidationError("MFA is not configured")
        challenge = MFAChallenge(
            user_id=user.id,
            method_id=method.id,
            challenge_type=TOTP_MFA_METHOD,
            expires_at=now_utc() + timedelta(minutes=settings.mfa_challenge_ttl_minutes),
        )
        return self.repo.add_challenge(challenge)

    def verify_challenge(self, challenge_id: str, code: str) -> MFAChallenge:
        challenge = self.repo.get_challenge(challenge_id)
        if not challenge:
            raise ValidationError("Invalid MFA challenge")
        if challenge.satisfied_at is not None:
            raise ConflictError("MFA challenge already completed")
        if challenge.expires_at < now_utc():
            raise AuthenticationError("MFA challenge expired")
        method = self.repo.get_active_method(challenge.user_id)
        if not method:
            raise ValidationError("MFA method unavailable")
        totp = pyotp.TOTP(decrypt_secret(method.secret_encrypted))
        if not totp.verify(code, valid_window=1):
            challenge.failed_attempts += 1
            raise AuthenticationError("Invalid MFA code")
        challenge.satisfied_at = now_utc()
        return challenge

    def disable(self, user: User, code: str) -> None:
        method = self.repo.get_active_method(user.id)
        if not method:
            raise ValidationError("MFA is not enabled")
        if user.require_mfa:
            raise ValidationError("MFA is required for this account")
        totp = pyotp.TOTP(decrypt_secret(method.secret_encrypted))
        if not totp.verify(code, valid_window=1):
            raise AuthenticationError("Invalid MFA code")
        method.disabled_at = now_utc()
