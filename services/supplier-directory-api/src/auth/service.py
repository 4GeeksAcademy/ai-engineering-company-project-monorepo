"""Identity business logic backed exclusively by TinyDB."""

from __future__ import annotations

import hashlib
import logging
import secrets
import threading
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import HTTPException
from passlib.hash import pbkdf2_sha256
from tinydb import Query

from src.auth.models import (
    AuditEventType, AuditLogEntry, Profile, ProfileUpdate, User, UserCreate, UserUpdate,
)
from src.auth.password_reset_token import PasswordResetToken
from src.common.database import db

logger = logging.getLogger(__name__)

# Prevent duplicate registrations within this single-process identity authority.
_identity_lock = threading.RLock()


def normalize_email(email: str) -> str:
    return email.strip().casefold()


def find_user_by_email(email: str) -> dict[str, Any] | None:
    query = Query()
    with _identity_lock:
        return db._db.table("users").get(query.email == normalize_email(email))


def get_user(user_id: str) -> dict[str, Any] | None:
    query = Query()
    with _identity_lock:
        return db._db.table("users").get(query.id == user_id)


def list_users() -> list[dict[str, Any]]:
    with _identity_lock:
        return list(db._db.table("users").all())


def get_profile(user_id: str) -> dict[str, Any] | None:
    query = Query()
    with _identity_lock:
        return db._db.table("profiles").get(query.user_id == user_id)


def create_user(data: UserCreate) -> dict[str, Any]:
    email = normalize_email(str(data.email))
    with _identity_lock:
        if find_user_by_email(email):
            raise HTTPException(
                status_code=409, detail="Email is already registered")
        user_id = str(uuid.uuid4())
        user = User(
            id=user_id,
            email=email,
            hashed_password=pbkdf2_sha256.hash(data.password),
            # Registration never grants privileges from caller input.
            role="user",
        ).model_dump(mode="json")
        profile = Profile(
            id=str(uuid.uuid4()), user_id=user_id, name=data.name,
            phone=data.phone, address=data.address,
        ).model_dump()
        # Both writes are within the same process lock; roll back on failure.
        users_table, profiles_table = db._db.table(
            "users"), db._db.table("profiles")
        users_table.insert(user)
        try:
            profiles_table.insert(profile)
        except Exception:
            users_table.remove(Query().id == user_id)
            raise
        return user


def update_user(user_id: str, data: UserUpdate) -> dict[str, Any]:
    with _identity_lock:
        user = get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        updates = data.model_dump(exclude_unset=True, exclude_none=True)
        if "email" in updates:
            updates["email"] = normalize_email(str(updates["email"]))
            duplicate = find_user_by_email(updates["email"])
            if duplicate and duplicate["id"] != user_id:
                raise HTTPException(
                    status_code=409, detail="Email is already registered")
        if "password" in updates:
            updates["hashed_password"] = pbkdf2_sha256.hash(updates.pop("password"))
        db._db.table("users").update(updates, Query().id == user_id)
        return get_user(user_id) or user


def delete_user(user_id: str) -> None:
    with _identity_lock:
        if not get_user(user_id):
            raise HTTPException(status_code=404, detail="User not found")
        db._db.table("profiles").remove(Query().user_id == user_id)
        db._db.table("users").remove(Query().id == user_id)


def update_profile(user_id: str, data: ProfileUpdate) -> dict[str, Any]:
    with _identity_lock:
        profile = get_profile(user_id)
        if not profile:
            raise HTTPException(status_code=404, detail="Profile not found")
        updates = data.model_dump(exclude_unset=True, exclude_none=True)
        db._db.table("profiles").update(updates, Query().user_id == user_id)
        return get_profile(user_id) or profile


def bootstrap_admin(email: str, password: str) -> None:
    """Create an initial administrator once; never overwrite or promote accounts."""
    if not email or not password:
        if email or password:
            raise ValueError(
                "BOOTSTRAP_ADMIN_EMAIL and BOOTSTRAP_ADMIN_PASSWORD must be set together")
        return
    if not 8 <= len(password) <= 128:
        raise ValueError(
            "BOOTSTRAP_ADMIN_PASSWORD must be between 8 and 128 characters")
    normalized_email = normalize_email(email)
    with _identity_lock:
        if find_user_by_email(normalized_email):
            return
        user_id = str(uuid.uuid4())
        user = User(
            id=user_id,
            email=normalized_email,
            hashed_password=pbkdf2_sha256.hash(password),
            role="admin",
        ).model_dump(mode="json")
        profile = Profile(id=str(uuid.uuid4()), user_id=user_id).model_dump()
        db._db.table("users").insert(user)
        db._db.table("profiles").insert(profile)


# ── Password Reset & Change ─────────────────────────────────


# In-memory rate-limit tracker: { normalized_email: [datetime, ...] }
_password_reset_requests: dict[str, list[datetime]] = {}
# Per-IP reset rate limit: { client_ip: [datetime, ...] }
_password_reset_ip_limits: dict[str, list[datetime]] = {}
# Per-user change rate limit: { user_id: [datetime, ...] }
_change_password_limits: dict[str, list[datetime]] = {}


def _hash_token(token: str) -> str:
    """Return the SHA-256 hex digest of a raw token."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def generate_reset_token() -> str:
    """Generate a cryptographically secure random token."""
    return secrets.token_urlsafe(48)


def create_password_reset_token(user_id: str) -> str:
    """Create and store a reset token. Returns the raw token (unhashed)."""
    from src.common.settings import settings

    raw_token = generate_reset_token()
    token_hash = _hash_token(raw_token)
    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=settings.password_reset_expire_minutes
    )
    record = PasswordResetToken(
        user_id=user_id, token_hash=token_hash, expires_at=expires_at
    ).model_dump(mode="json")
    db._db.table("password_reset_tokens").insert(record)
    return raw_token


def verify_password_reset_token(raw_token: str) -> str | None:
    """
    Verify, consume, and return the user_id of a valid reset token.
    Returns None if token is invalid, expired, or already used.
    """
    token_hash = _hash_token(raw_token)
    TokenQ = Query()
    table = db._db.table("password_reset_tokens")
    record = table.get(TokenQ.token_hash == token_hash)

    if record is None:
        return None  # Token not found

    try:
        token = PasswordResetToken(**record)
    except Exception:
        return None  # Malformed record

    if not token.is_valid:
        return None  # Expired or already used

    # ── Consume: mark as used ───────────────────────────────
    table.update(
        {"used_at": datetime.now(timezone.utc).isoformat()},
        TokenQ.token_hash == token_hash,
    )
    return token.user_id


def check_password_reset_rate_limit(email: str) -> bool:
    """
    Check if this email has exceeded the rate limit for forgot-password requests.
    Returns True if allowed, False if rate-limited.
    """
    from src.common.settings import settings

    normalized = email.strip().casefold()
    now = datetime.now(timezone.utc)
    window_start = now - timedelta(
        minutes=settings.password_reset_rate_limit_minutes
    )

    timestamps = _password_reset_requests.get(normalized, [])
    timestamps = [ts for ts in timestamps if ts > window_start]

    if len(timestamps) >= settings.password_reset_rate_limit_max:
        _password_reset_requests[normalized] = timestamps
        return False  # Rate-limited

    timestamps.append(now)
    _password_reset_requests[normalized] = timestamps
    return True


def check_ip_rate_limit(client_ip: str, limits: dict[str, list[datetime]],
                        window_minutes: int, max_requests: int) -> bool:
    """Check rate limit keyed by client IP. Returns True if allowed."""
    now = datetime.now(timezone.utc)
    window_start = now - timedelta(minutes=window_minutes)

    timestamps = limits.get(client_ip, [])
    timestamps = [ts for ts in timestamps if ts > window_start]

    if len(timestamps) >= max_requests:
        limits[client_ip] = timestamps
        return False

    timestamps.append(now)
    limits[client_ip] = timestamps
    return True


# ── Audit Log ───────────────────────────────────────────────


def record_audit_event(
    event_type: AuditEventType,
    email: str = "",
    user_id: str = "",
    ip_address: str = "",
    success: bool = True,
    detail: str = "",
) -> None:
    """Record a security-audit event in the database."""
    entry = AuditLogEntry(
        id=str(uuid.uuid4()),
        event_type=event_type,
        email=email,
        user_id=user_id,
        ip_address=ip_address,
        success=success,
        detail=detail,
    ).model_dump(mode="json")
    db._db.table("audit_log").insert(entry)
    logger.info("Audit: %s | email=%s user_id=%s ip=%s success=%s | %s",
                event_type, email, user_id, ip_address, success, detail)


def change_password(
    user_id: str, current_password: str, new_password: str, client_ip: str = "",
) -> None:
    """
    Change a user's password after verifying the current password.
    Raises HTTPException(403) if current password is wrong.
    """
    from src.auth.security import authenticate_password

    user = get_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if not authenticate_password(
        current_password, user.get("hashed_password", "")
    ):
        record_audit_event(
            event_type="password_change_failed",
            user_id=user_id,
            email=user.get("email", ""),
            ip_address=client_ip,
            success=False,
            detail="Incorrect current password",
        )
        raise HTTPException(status_code=403, detail="Current password is incorrect")
    update_user(user_id, UserUpdate(password=new_password))
    record_audit_event(
        event_type="password_changed",
        user_id=user_id,
        email=user.get("email", ""),
        ip_address=client_ip,
        success=True,
        detail="Password changed successfully",
    )


def initiate_password_reset(email: str, client_ip: str = "") -> None:
    """
    Initiate a password reset for the given email.
    Always succeeds silently to prevent user enumeration.
    """
    from src.common.settings import settings
    from src.auth.email_service import get_email_backend

    user = find_user_by_email(email)
    if not user:
        logger.info(
            "Password reset requested for unknown email (silently ignored): %s",
            email,
        )
        record_audit_event(
            event_type="password_reset_requested",
            email=email,
            ip_address=client_ip,
            success=True,
            detail="Password reset requested for unknown email (silently ignored — anti-enumeration)",
        )
        return  # No user — silent success (anti-enumeration)

    raw_token = create_password_reset_token(user["id"])
    reset_url = f"{settings.frontend_base_url}/reset-password?token={raw_token}"
    record_audit_event(
        event_type="password_reset_requested",
        email=email,
        user_id=user["id"],
        ip_address=client_ip,
        success=True,
        detail="Password reset token generated and email queued",
    )
    try:
        backend = get_email_backend()
        backend.send_password_reset(to_email=email, reset_url=reset_url)
    except Exception:
        logger.exception("Failed to send password reset email to %s", email)
        record_audit_event(
            event_type="password_reset_requested",
            email=email,
            user_id=user["id"],
            ip_address=client_ip,
            success=False,
            detail="Password reset token generated but email delivery failed",
        )


def clean_expired_tokens() -> None:
    """Clean expired/used tokens to prevent table bloat. Call on startup."""
    TokenQ = Query()
    table = db._db.table("password_reset_tokens")
    now = datetime.now(timezone.utc)
    expired = table.search(TokenQ.expires_at < now.isoformat())
    for _rec in expired:
        table.remove(doc_ids=[_rec.doc_id])  # type: ignore[union-attr]
    logger.info("Cleaned %d expired password reset tokens", len(expired))
