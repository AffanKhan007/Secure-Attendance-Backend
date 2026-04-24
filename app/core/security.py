import base64
import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import jwt
from cryptography.fernet import Fernet
from pwdlib import PasswordHash

from app.core.config import settings
from app.core.constants import ACCESS_TOKEN_TYPE, PREAUTH_TOKEN_TYPE

password_hasher = PasswordHash.recommended()


def _fernet() -> Fernet:
    key_material = hashlib.sha256(settings.secret_key.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(key_material))


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return password_hasher.verify(password, password_hash)


def now_utc() -> datetime:
    return datetime.now(UTC)


def build_access_token(user_id: str, session_id: str, permissions: list[str]) -> str:
    issued_at = now_utc()
    payload = {
        "sub": user_id,
        "exp": issued_at + timedelta(minutes=settings.access_token_ttl_minutes),
        "iat": issued_at,
        "jti": str(uuid4()),
        "sid": session_id,
        "typ": ACCESS_TOKEN_TYPE,
        "permissions": permissions,
    }
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def build_preauth_token(user_id: str, purpose: str, challenge_id: str | None = None) -> str:
    issued_at = now_utc()
    payload = {
        "sub": user_id,
        "exp": issued_at + timedelta(minutes=settings.preauth_token_ttl_minutes),
        "iat": issued_at,
        "jti": str(uuid4()),
        "typ": PREAUTH_TOKEN_TYPE,
        "purpose": purpose,
    }
    if challenge_id:
        payload["challenge_id"] = challenge_id
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def decode_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, settings.secret_key, algorithms=["HS256"])


def generate_opaque_token() -> str:
    return secrets.token_urlsafe(48)


def hash_opaque_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def encrypt_secret(value: str) -> str:
    return _fernet().encrypt(value.encode("utf-8")).decode("utf-8")


def decrypt_secret(value: str) -> str:
    return _fernet().decrypt(value.encode("utf-8")).decode("utf-8")
