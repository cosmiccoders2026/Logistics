"""JWT access/refresh token utilities, SHA-256 token hashing, password policy, and bcrypt hashing."""

import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple
from uuid import uuid4

import jwt
from passlib.context import CryptContext

from app.core.config import get_settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

_UPPER_RE = re.compile(r"[A-Z]")
_LOWER_RE = re.compile(r"[a-z]")
_DIGIT_RE = re.compile(r"[0-9]")
_SPECIAL_RE = re.compile(r"[^A-Za-z0-9\s]")


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    if not plain_password or not hashed_password:
        return False
    return pwd_context.verify(plain_password, hashed_password)


def validate_password_policy(password: str) -> str:
    """Enforce production password complexity requirements.

    Requires 8-128 characters with uppercase, lowercase, numeric, and special characters.
    """
    if not isinstance(password, str) or len(password.strip()) < 8:
        raise ValueError("Password must contain at least 8 non-whitespace characters.")
    if len(password) > 128:
        raise ValueError("Password must not exceed 128 characters.")
    if not _UPPER_RE.search(password):
        raise ValueError("Password must include at least one uppercase letter.")
    if not _LOWER_RE.search(password):
        raise ValueError("Password must include at least one lowercase letter.")
    if not _DIGIT_RE.search(password):
        raise ValueError("Password must include at least one number.")
    if not _SPECIAL_RE.search(password):
        raise ValueError("Password must include at least one special character.")
    return password


def hash_token(raw_token: str) -> str:
    """Return deterministic SHA-256 hex digest for storing opaque or JWT refresh tokens."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def verify_token_hash(raw_token: str, stored_hash: str) -> bool:
    """Constant-time comparison between a raw token digest and stored SHA-256 hash."""
    return hmac.compare_digest(hash_token(raw_token), stored_hash)


def generate_opaque_token(nbytes: int = 32) -> str:
    """Generate a URL-safe cryptographically strong single-use token."""
    return secrets.token_urlsafe(nbytes)


def mask_email(email: str) -> str:
    """Mask email local-part for safe security audit logs (never exposes raw credentials)."""
    cleaned = email.strip().lower()
    if "@" not in cleaned:
        return "***"
    local, domain = cleaned.split("@", 1)
    if len(local) <= 2:
        masked_local = "*" * len(local)
    else:
        masked_local = f"{local[0]}{'*' * (len(local) - 2)}{local[-1]}"
    return f"{masked_local}@{domain}"


def utc_now() -> datetime:
    """Return current timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


def ensure_utc(dt: datetime) -> datetime:
    """Ensure datetime is timezone-aware UTC (handles naive SQLite datetimes)."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def create_access_token(
    subject: str,
    role: str,
    branch_id: Optional[str] = None,
    expires_delta: Optional[timedelta] = None,
    session_id: Optional[str] = None,
) -> Tuple[str, str, datetime]:
    """Create a signed JWT access token with issuer, audience, type, and optional session ID.

    Returns (encoded_token, jti, expires_at).
    """
    settings = get_settings()
    now = utc_now()
    expire = now + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    jti = str(uuid4())
    payload: Dict[str, Any] = {
        "sub": subject,
        "role": role,
        "branch_id": branch_id,
        "type": "access",
        "jti": jti,
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
        "iat": now,
        "nbf": now,
        "exp": expire,
    }
    if session_id is not None:
        payload["sid"] = session_id
    encoded = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded, jti, expire


def create_refresh_token(
    subject: str,
    expires_delta: Optional[timedelta] = None,
    session_id: Optional[str] = None,
    family_id: Optional[str] = None,
) -> Tuple[str, str, datetime]:
    """Create a signed JWT refresh token containing jti, issuer, audience, and session link.

    Returns (encoded_token, jti, expires_at).
    """
    settings = get_settings()
    now = utc_now()
    expire = now + (expires_delta or timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS))
    jti = str(uuid4())
    payload: Dict[str, Any] = {
        "sub": subject,
        "type": "refresh",
        "jti": jti,
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
        "iat": now,
        "nbf": now,
        "exp": expire,
    }
    if session_id is not None:
        payload["sid"] = session_id
    if family_id is not None:
        payload["fid"] = family_id
    encoded = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded, jti, expire


def decode_token(token: str) -> Dict[str, Any]:
    """Decode and strictly verify JWT signature, expiry, issuer, audience, and required claims."""
    settings = get_settings()
    return jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
        issuer=settings.JWT_ISSUER,
        audience=settings.JWT_AUDIENCE,
        options={"require": ["exp", "iat", "sub", "type", "jti"]},
    )
