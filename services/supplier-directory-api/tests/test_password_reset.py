"""Integration tests for the forgot-password and reset-password flow."""

from __future__ import annotations

import sys
from pathlib import Path
from datetime import datetime, timedelta, timezone
import pytest
from fastapi.testclient import TestClient

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.app import app
from src.auth.password_reset_token import PasswordResetToken
from src.auth.service import (
    _hash_token, create_password_reset_token, generate_reset_token,
)
from src.common.database import db
from src.common.settings import settings

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_tables():
    """Clean all tables used in these tests."""
    for table in ("users", "profiles", "suppliers", "password_reset_tokens", "audit_log"):
        for record in db.list_(table):
            db.delete(table, record["id"])
    app.dependency_overrides.clear()
    # Reset in-memory rate-limit state
    from src.auth.service import _password_reset_requests, _password_reset_ip_limits
    _password_reset_requests.clear()
    _password_reset_ip_limits.clear()
    yield
    app.dependency_overrides.clear()


def _create_test_user(monkeypatch) -> dict:
    """Helper: register and return a test user dict."""
    monkeypatch.setattr(settings, "registration_secret", "test-secret")
    monkeypatch.setattr(settings, "jwt_secret_key", "test-signing-key-that-is-long-enough-123")
    resp = client.post(
        "/users",
        json={"email": "reset-test@example.com", "password": "safe-password-123"},
        headers={"X-Registration-Secret": "test-secret"},
    )
    assert resp.status_code == 201
    return resp.json()


# ── forgot-password tests ───────────────────────────────────


def test_forgot_password_existing_email_returns_202(monkeypatch):
    user = _create_test_user(monkeypatch)
    resp = client.post("/auth/forgot-password", json={"email": user["email"]})
    assert resp.status_code == 202
    data = resp.json()
    assert "message" in data
    assert "sent" in data["message"].lower()


def test_forgot_password_unknown_email_returns_202(monkeypatch):
    """Unknown emails also return 202 to prevent user enumeration."""
    resp = client.post(
        "/auth/forgot-password",
        json={"email": "nonexistent@example.com"},
    )
    assert resp.status_code == 202
    data = resp.json()
    assert "message" in data


def test_forgot_password_rate_limit_exceeded(monkeypatch):
    """4th request in the sliding window returns 429."""
    monkeypatch.setattr(settings, "password_reset_rate_limit_max", 3)
    user = _create_test_user(monkeypatch)

    # First 3 should succeed
    for _ in range(3):
        resp = client.post("/auth/forgot-password", json={"email": user["email"]})
        assert resp.status_code == 202

    # 4th should be rate-limited
    resp = client.post("/auth/forgot-password", json={"email": user["email"]})
    assert resp.status_code == 429


# ── reset-password tests ────────────────────────────────────


def _create_valid_reset_token(user_id: str) -> str:
    """Helper: create a valid reset token and return the raw token."""
    return create_password_reset_token(user_id)


def _get_user_auth_token(email: str, password: str) -> str:
    """Helper: login and return the access token."""
    resp = client.post("/auth/login", data={"username": email, "password": password})
    assert resp.status_code == 200
    return resp.json()["access_token"]


def test_reset_password_valid_token(monkeypatch):
    monkeypatch.setattr(settings, "jwt_secret_key", "test-signing-key-that-is-long-enough-123")
    monkeypatch.setattr(settings, "password_reset_expire_minutes", 60)
    user = _create_test_user(monkeypatch)

    raw_token = _create_valid_reset_token(user["id"])
    new_password = "new-secure-password-456"

    resp = client.post("/auth/reset-password", json={
        "token": raw_token,
        "new_password": new_password,
    })
    assert resp.status_code == 200
    assert "updated" in resp.json()["message"].lower()

    # Login with the new password should succeed
    token = _get_user_auth_token("reset-test@example.com", new_password)
    assert token


def test_reset_password_expired_token(monkeypatch):
    monkeypatch.setattr(settings, "jwt_secret_key", "test-signing-key-that-is-long-enough-123")
    user = _create_test_user(monkeypatch)

    # Create an already-expired token by manually inserting one
    from tinydb import Query
    raw_token = generate_reset_token()
    token_hash = _hash_token(raw_token)
    expired = PasswordResetToken(
        user_id=user["id"],
        token_hash=token_hash,
        expires_at=datetime.now(timezone.utc) - timedelta(minutes=1),
    ).model_dump(mode="json")
    db._db.table("password_reset_tokens").insert(expired)

    resp = client.post("/auth/reset-password", json={
        "token": raw_token,
        "new_password": "new-password-789",
    })
    assert resp.status_code == 422


def test_reset_password_used_token(monkeypatch):
    monkeypatch.setattr(settings, "jwt_secret_key", "test-signing-key-that-is-long-enough-123")
    monkeypatch.setattr(settings, "password_reset_expire_minutes", 60)
    user = _create_test_user(monkeypatch)

    raw_token = _create_valid_reset_token(user["id"])
    new_password = "new-password-abc"

    # First use — should succeed
    resp1 = client.post("/auth/reset-password", json={
        "token": raw_token,
        "new_password": new_password,
    })
    assert resp1.status_code == 200

    # Second use — should fail (already consumed)
    resp2 = client.post("/auth/reset-password", json={
        "token": raw_token,
        "new_password": "another-password-xyz",
    })
    assert resp2.status_code == 422


def test_reset_password_invalid_token(monkeypatch):
    monkeypatch.setattr(settings, "jwt_secret_key", "test-signing-key-that-is-long-enough-123")
    _create_test_user(monkeypatch)

    resp = client.post("/auth/reset-password", json={
        "token": "this-is-a-garbage-token-that-does-not-exist",
        "new_password": "new-password-999",
    })
    assert resp.status_code == 422


def test_reset_password_updates_login(monkeypatch):
    """After reset, the new password works and the old password doesn't."""
    monkeypatch.setattr(settings, "jwt_secret_key", "test-signing-key-that-is-long-enough-123")
    monkeypatch.setattr(settings, "password_reset_expire_minutes", 60)
    user = _create_test_user(monkeypatch)

    raw_token = _create_valid_reset_token(user["id"])
    new_password = "brand-new-password-777"

    # Reset
    resp = client.post("/auth/reset-password", json={
        "token": raw_token,
        "new_password": new_password,
    })
    assert resp.status_code == 200

    # Login with new password — succeeds
    token = _get_user_auth_token("reset-test@example.com", new_password)
    assert token

    # Login with old password — fails
    resp = client.post("/auth/login", data={
        "username": "reset-test@example.com",
        "password": "safe-password-123",
    })
    assert resp.status_code == 401


def test_reset_password_old_password_fails(monkeypatch):
    """After reset, logging in with the old password should fail (same as above but explicit)."""
    monkeypatch.setattr(settings, "jwt_secret_key", "test-signing-key-that-is-long-enough-123")
    monkeypatch.setattr(settings, "password_reset_expire_minutes", 60)
    user = _create_test_user(monkeypatch)

    raw_token = _create_valid_reset_token(user["id"])
    new_password = "new-password-888"

    # Reset
    client.post("/auth/reset-password", json={
        "token": raw_token,
        "new_password": new_password,
    })

    # Old password should fail
    resp = client.post("/auth/login", data={
        "username": "reset-test@example.com",
        "password": "safe-password-123",
    })
    assert resp.status_code == 401


# ── Audit Log Tests ────────────────────────────────────────


def test_audit_log_records_forgot_password(monkeypatch):
    """A forgot-password request creates an audit log entry."""
    user = _create_test_user(monkeypatch)
    client.post("/auth/forgot-password", json={"email": user["email"]})

    audit_records = db.list_("audit_log")
    entries = [r for r in audit_records if r.get("event_type") == "password_reset_requested"]
    assert len(entries) >= 1
    assert entries[0]["success"] is True
    assert entries[0]["email"] == user["email"]


def test_audit_log_records_reset_password(monkeypatch):
    """A completed password reset creates an audit log entry."""
    monkeypatch.setattr(settings, "jwt_secret_key", "test-signing-key-that-is-long-enough-123")
    monkeypatch.setattr(settings, "password_reset_expire_minutes", 60)
    user = _create_test_user(monkeypatch)

    raw_token = _create_valid_reset_token(user["id"])
    client.post("/auth/reset-password", json={
        "token": raw_token,
        "new_password": "brand-new-password-999",
    })

    audit_records = db.list_("audit_log")
    completed = [r for r in audit_records if r.get("event_type") == "password_reset_completed"]
    assert len(completed) >= 1
    assert completed[0]["success"] is True
    assert completed[0]["user_id"] == user["id"]


def test_audit_log_records_failed_reset(monkeypatch):
    """An invalid token reset creates a failure audit log entry."""
    monkeypatch.setattr(settings, "jwt_secret_key", "test-signing-key-that-is-long-enough-123")
    _create_test_user(monkeypatch)

    client.post("/auth/reset-password", json={
        "token": "invalid-token-that-does-not-exist",
        "new_password": "new-password-999",
    })

    audit_records = db.list_("audit_log")
    failed = [r for r in audit_records if r.get("event_type") == "password_reset_failed"]
    assert len(failed) >= 1
    assert failed[0]["success"] is False
