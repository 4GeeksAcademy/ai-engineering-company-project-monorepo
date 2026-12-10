"""Integration tests for the change-password endpoint (authenticated)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.app import app
from src.common.database import db
from src.common.settings import settings

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_tables():
    for table in ("users", "profiles", "suppliers", "password_reset_tokens", "audit_log"):
        for record in db.list_(table):
            db.delete(table, record["id"])
    app.dependency_overrides.clear()
    # Reset in-memory rate-limit state for change-password
    from src.auth.service import _change_password_limits
    _change_password_limits.clear()
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def user_headers(monkeypatch) -> dict[str, str]:
    """Create a test user and return auth headers."""
    monkeypatch.setattr(settings, "registration_secret", "test-secret")
    monkeypatch.setattr(settings, "jwt_secret_key", "test-signing-key-that-is-long-enough-123")
    monkeypatch.setattr(settings, "password_reset_expire_minutes", 60)

    resp = client.post(
        "/users",
        json={"email": "change-test@example.com", "password": "current-password-123"},
        headers={"X-Registration-Secret": "test-secret"},
    )
    assert resp.status_code == 201

    login_resp = client.post("/auth/login", data={
        "username": "change-test@example.com",
        "password": "current-password-123",
    })
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# ── Tests ───────────────────────────────────────────────────


def test_change_password_valid(user_headers):
    """Changing password with correct current password succeeds."""
    resp = client.post(
        "/auth/change-password",
        json={"current_password": "current-password-123", "new_password": "new-password-456"},
        headers=user_headers,
    )
    assert resp.status_code == 200
    assert "changed" in resp.json()["message"].lower()


def test_change_password_wrong_current(user_headers):
    """Wrong current password returns 403."""
    resp = client.post(
        "/auth/change-password",
        json={"current_password": "wrong-current-password", "new_password": "new-password-456"},
        headers=user_headers,
    )
    assert resp.status_code == 403


def test_change_password_unauthenticated(monkeypatch):
    """No Bearer token returns 401."""
    monkeypatch.setattr(settings, "jwt_secret_key", "test-signing-key-that-is-long-enough-123")
    resp = client.post(
        "/auth/change-password",
        json={"current_password": "whatever", "new_password": "new-password-456"},
    )
    assert resp.status_code == 401


def test_change_password_short_new(user_headers):
    """New password less than 8 characters returns 422."""
    resp = client.post(
        "/auth/change-password",
        json={"current_password": "current-password-123", "new_password": "short"},
        headers=user_headers,
    )
    assert resp.status_code == 422


def test_change_password_login_with_new(user_headers):
    """After changing password, login with the new password works."""
    # Change
    resp = client.post(
        "/auth/change-password",
        json={"current_password": "current-password-123", "new_password": "new-password-789"},
        headers=user_headers,
    )
    assert resp.status_code == 200

    # Login with new password
    resp = client.post("/auth/login", data={
        "username": "change-test@example.com",
        "password": "new-password-789",
    })
    assert resp.status_code == 200
    assert "access_token" in resp.json()


def test_change_password_login_with_old(user_headers):
    """After changing password, login with the old password fails."""
    # Change
    client.post(
        "/auth/change-password",
        json={"current_password": "current-password-123", "new_password": "new-password-789"},
        headers=user_headers,
    )

    # Login with old password
    resp = client.post("/auth/login", data={
        "username": "change-test@example.com",
        "password": "current-password-123",
    })
    assert resp.status_code == 401


def test_change_password_rate_limited(user_headers, monkeypatch):
    """4th change in 5 minutes returns 429."""
    monkeypatch.setattr(settings, "password_reset_rate_limit_max", 3)
    current_pwd = "current-password-123"
    # First 3 should succeed (update current password each time)
    for i in range(3):
        new_pwd = f"new-pwd-{i:04d}"
        resp = client.post(
            "/auth/change-password",
            json={"current_password": current_pwd, "new_password": new_pwd},
            headers=user_headers,
        )
        assert resp.status_code == 200, f"Attempt {i}: expected 200, got {resp.status_code}"
        current_pwd = new_pwd  # The password has changed

    # 4th should be rate-limited
    resp = client.post(
        "/auth/change-password",
        json={"current_password": current_pwd, "new_password": "new-pwd-9999"},
        headers=user_headers,
    )
    assert resp.status_code == 429


# ── Audit Log Tests ────────────────────────────────────────


def test_audit_log_records_change_password(user_headers):
    """A successful password change creates an audit log entry."""
    client.post(
        "/auth/change-password",
        json={"current_password": "current-password-123", "new_password": "new-password-456"},
        headers=user_headers,
    )

    audit_records = db.list_("audit_log")
    entries = [r for r in audit_records if r.get("event_type") == "password_changed"]
    assert len(entries) >= 1
    assert entries[0]["success"] is True


def test_audit_log_records_change_password_failure(user_headers):
    """A failed password change (wrong current password) creates an audit log entry."""
    client.post(
        "/auth/change-password",
        json={"current_password": "wrong-current-password", "new_password": "new-password-456"},
        headers=user_headers,
    )

    audit_records = db.list_("audit_log")
    entries = [r for r in audit_records if r.get("event_type") == "password_change_failed"]
    assert len(entries) >= 1
    assert entries[0]["success"] is False
