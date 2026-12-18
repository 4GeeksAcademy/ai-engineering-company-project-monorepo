"""
Tests for the login endpoint (POST /auth/login).

Covers:
- Happy path: valid JSON and form-encoded logins, token response
- Edge cases: case-insensitive email, special characters, freshly registered user
- Failure modes: wrong password, unknown user, empty fields, inactive account
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.common.settings import settings


# ── Helpers ─────────────────────────────────────────────────


def _register_user(
    client: TestClient,
    email: str = "login-test@example.com",
    password: str = "secure-password-123",
) -> None:
    """Register a test user."""
    settings.registration_secret = "test-registration-secret"
    resp = client.post(
        "/users",
        json={"email": email, "password": password},
        headers={"X-Registration-Secret": "test-registration-secret"},
    )
    assert resp.status_code == 201


# ═══════════════════════════════════════════════════════════
# Happy Path
# ═══════════════════════════════════════════════════════════


class TestLoginHappyPath:
    """Valid login scenarios."""

    def test_login_with_valid_credentials(self, client: TestClient):
        """Log in with valid email and password — returns 200 and a token."""
        _register_user(client)
        response = client.post(
            "/auth/login",
            data={"username": "login-test@example.com", "password": "secure-password-123"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    def test_login_via_json(self, client: TestClient):
        """Log in using JSON content-type."""
        _register_user(client)
        response = client.post(
            "/auth/login",
            json={"email": "login-test@example.com", "password": "secure-password-123"},
        )
        assert response.status_code == 200
        assert "access_token" in response.json()

    def test_token_is_usable(self, client: TestClient):
        """The returned token can be used to access protected endpoints."""
        _register_user(client)
        login_resp = client.post(
            "/auth/login",
            data={"username": "login-test@example.com", "password": "secure-password-123"},
        )
        token = login_resp.json()["access_token"]
        me_resp = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me_resp.status_code == 200
        assert me_resp.json()["email"] == "login-test@example.com"


# ═══════════════════════════════════════════════════════════
# Edge Cases
# ═══════════════════════════════════════════════════════════


class TestLoginEdgeCases:
    """Boundary and special-case login scenarios."""

    def test_email_case_insensitivity(self, client: TestClient):
        """Email case is folded during login."""
        _register_user(client, email="CaseSensitive@example.com")
        response = client.post(
            "/auth/login",
            data={"username": "CASESENSITIVE@example.com", "password": "secure-password-123"},
        )
        assert response.status_code == 200

    def test_password_with_special_characters(self, client: TestClient):
        """Password containing special characters is handled correctly."""
        special_pass = "P@$$w0rd!#$%&*()"
        _register_user(client, email="special@example.com", password=special_pass)
        response = client.post(
            "/auth/login",
            data={"username": "special@example.com", "password": special_pass},
        )
        assert response.status_code == 200

    def test_newly_registered_user_login(self, client: TestClient):
        """A user can log in immediately after registration."""
        _register_user(client, email="fresh@example.com")
        response = client.post(
            "/auth/login",
            data={"username": "fresh@example.com", "password": "secure-password-123"},
        )
        assert response.status_code == 200


# ═══════════════════════════════════════════════════════════
# Failure Modes
# ═══════════════════════════════════════════════════════════


class TestLoginFailureModes:
    """Scenarios that should reject login."""

    def test_incorrect_password(self, client: TestClient):
        """Wrong password returns 401."""
        _register_user(client)
        response = client.post(
            "/auth/login",
            data={"username": "login-test@example.com", "password": "wrong-password"},
        )
        assert response.status_code == 401

    def test_unknown_user(self, client: TestClient):
        """Unknown email returns 401."""
        response = client.post(
            "/auth/login",
            data={"username": "unknown@example.com", "password": "some-password"},
        )
        assert response.status_code == 401

    def test_empty_email(self, client: TestClient):
        """Empty email field returns 401 or 422."""
        response = client.post(
            "/auth/login",
            data={"username": "", "password": "some-password"},
        )
        assert response.status_code in (401, 422)

    def test_empty_password(self, client: TestClient):
        """Empty password field returns 401 or 422."""
        _register_user(client)
        response = client.post(
            "/auth/login",
            data={"username": "login-test@example.com", "password": ""},
        )
        assert response.status_code in (401, 422)

    def test_inactive_account(self, client: TestClient, inactive_user_id: str):
        """Inactive/disabled account returns 401."""
        # We need to create the inactive user directly since registration creates active users.
        # The inactive_user_id fixture already did that. Now try to log in.
        # Since we created it via fixture without going through registration,
        # we know the password is "inactive-password-123"
        response = client.post(
            "/auth/login",
            data={"username": "inactive@example.com", "password": "inactive-password-123"},
        )
        assert response.status_code == 401