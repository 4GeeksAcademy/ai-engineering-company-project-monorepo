"""
Tests for the user registration endpoint (POST /users).

Covers:
- Happy path: valid registration, password hashing, response shape
- Edge cases: min-length password, uppercase email, long username
- Failure modes: duplicate email, missing fields, invalid email, wrong secret
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.common.database import db
from src.common.settings import settings

# ── Helpers ─────────────────────────────────────────────────


def _register(
    client: TestClient,
    email: str = "newuser@example.com",
    password: str = "secure-password-123",
    secret: str = "test-registration-secret",
    **overrides,
) -> pytest.FixtureRequest:
    """Send a POST /users with the given payload. Registration must be enabled."""
    settings.registration_secret = secret
    payload = {"email": email, "password": password, **overrides}
    return client.post(
        "/users",
        json=payload,
        headers={"X-Registration-Secret": secret},
    )


# ═══════════════════════════════════════════════════════════
# Happy Path
# ═══════════════════════════════════════════════════════════


class TestRegisterHappyPath:
    """Valid registration scenarios."""

    def test_register_valid_user(self, client: TestClient):
        """Register a user with valid credentials — returns 201."""
        response = _register(client)
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "newuser@example.com"
        assert data["role"] == "user"
        assert data["is_active"] is True
        assert "id" in data
        assert "hashed_password" not in data  # never expose hash

    def test_password_stored_as_hash(self, client: TestClient):
        """Password is hashed, never stored in plaintext."""
        response = _register(client)
        assert response.status_code == 201
        user_id = response.json()["id"]
        # Direct DB check
        from tinydb import Query
        user = db._db.table("users").get(Query().id == user_id)
        assert user is not None
        assert user["hashed_password"] != "secure-password-123"
        assert user["hashed_password"].startswith("$pbkdf2-sha256$")

    def test_register_creates_profile(self, client: TestClient):
        """Registration also creates a profile record."""
        response = _register(client, name="Jane Doe", phone="555-0200", address="London")
        assert response.status_code == 201
        user_id = response.json()["id"]
        from tinydb import Query
        profile = db._db.table("profiles").get(Query().user_id == user_id)
        assert profile is not None
        assert profile["name"] == "Jane Doe"
        assert profile["phone"] == "555-0200"


# ═══════════════════════════════════════════════════════════
# Edge Cases
# ═══════════════════════════════════════════════════════════


class TestRegisterEdgeCases:
    """Boundary and special-case registration scenarios."""

    def test_password_minimum_length(self, client: TestClient):
        """Password at minimum allowed length (8 chars)."""
        response = _register(client, email="minpass@example.com", password="Abcd1234")
        assert response.status_code == 201
        assert response.json()["email"] == "minpass@example.com"

    def test_password_below_minimum_length(self, client: TestClient):
        """Password shorter than 8 chars is rejected."""
        response = _register(client, email="shortpass@example.com", password="Abc123")
        assert response.status_code == 422

    def test_email_with_uppercase(self, client: TestClient):
        """Email containing uppercase letters is normalised (case-folded)."""
        response = _register(client, email="UPPERCASE@Example.com")
        assert response.status_code == 201
        assert response.json()["email"] == "uppercase@example.com"

    def test_long_but_valid_username(self, client: TestClient):
        """Long name field does not cause errors."""
        long_name = "A" * 200
        response = _register(client, name=long_name)
        assert response.status_code == 201

    def test_registration_forces_user_role(self, client: TestClient):
        """Admin role requested via payload is ignored — always 'user'."""
        response = _register(client, role="admin")
        assert response.status_code == 201
        assert response.json()["role"] == "user"


# ═══════════════════════════════════════════════════════════
# Failure Modes
# ═══════════════════════════════════════════════════════════


class TestRegisterFailureModes:
    """Scenarios that should reject registration."""

    def test_duplicate_email(self, client: TestClient):
        """Registering the same email twice is rejected with 409."""
        _register(client, email="dup@example.com")
        response = _register(client, email="dup@example.com")
        assert response.status_code == 409
        assert "already registered" in response.json()["detail"].lower()

    def test_duplicate_email_case_insensitive(self, client: TestClient):
        """Emails differing only by case are treated as duplicates."""
        _register(client, email="CaseDup@example.com")
        response = _register(client, email="casedup@example.com")
        assert response.status_code == 409

    def test_empty_email(self, client: TestClient):
        """Empty email is rejected."""
        response = _register(client, email="")
        assert response.status_code == 422

    def test_empty_password(self, client: TestClient):
        """Empty string password is rejected."""
        response = _register(client, email="emptypass@example.com", password="")
        assert response.status_code == 422

    def test_invalid_email_format(self, client: TestClient):
        """Malformed email address is rejected."""
        response = _register(client, email="not-an-email")
        assert response.status_code == 422

    def test_missing_email_field(self, client: TestClient):
        """Omitting the email field entirely is rejected."""
        settings.registration_secret = "test-registration-secret"
        response = client.post(
            "/users",
            json={"password": "secure-password-123"},
            headers={"X-Registration-Secret": "test-registration-secret"},
        )
        assert response.status_code == 422

    def test_missing_password_field(self, client: TestClient):
        """Omitting the password field is rejected."""
        settings.registration_secret = "test-registration-secret"
        response = client.post(
            "/users",
            json={"email": "nopass@example.com"},
            headers={"X-Registration-Secret": "test-registration-secret"},
        )
        assert response.status_code == 422

    def test_registration_disabled_without_secret(self, client: TestClient):
        """No registration_secret configured — endpoint returns 503."""
        settings.registration_secret = ""
        response = client.post(
            "/users",
            json={"email": "disabled@example.com", "password": "secure-password-123"},
        )
        assert response.status_code == 503
        assert "unavailable" in response.json()["detail"].lower()

    def test_wrong_registration_secret(self, client: TestClient):
        """Wrong X-Registration-Secret header returns 403."""
        settings.registration_secret = "real-secret"
        response = client.post(
            "/users",
            json={"email": "wrongsecret@example.com", "password": "secure-password-123"},
            headers={"X-Registration-Secret": "wrong-secret"},
        )
        assert response.status_code == 403

    def test_missing_registration_header(self, client: TestClient):
        """Missing X-Registration-Secret header returns 403."""
        settings.registration_secret = "real-secret"
        response = client.post(
            "/users",
            json={"email": "noheader@example.com", "password": "secure-password-123"},
        )
        assert response.status_code == 403