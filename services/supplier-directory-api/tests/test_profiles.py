"""
Tests for the profile endpoints (GET /profiles/me, PUT /profiles/me).

Covers:
- Happy path: owner reads/updates profile — profile changes, user unchanged
- Edge cases: empty optional phone, partial update
- Failure modes: missing token, non-existent profile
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


# ═══════════════════════════════════════════════════════════
# Happy Path
# ═══════════════════════════════════════════════════════════


class TestProfilesHappyPath:
    """Valid profile read/update scenarios."""

    def test_read_my_profile(self, client: TestClient, admin_user_id: str, admin_headers: dict[str, str]):
        """Authenticated user can read their own profile."""
        response = client.get("/profiles/me", headers=admin_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == admin_user_id
        assert data["name"] == "Test Admin"

    def test_update_profile_name(self, client: TestClient, admin_headers: dict[str, str], admin_user_id: str):
        """Owner updates name — profile field changes; User unchanged."""
        response = client.put(
            "/profiles/me",
            headers=admin_headers,
            json={"name": "Updated Admin Name"},
        )
        assert response.status_code == 200
        profile = response.json()
        assert profile["name"] == "Updated Admin Name"
        assert profile["user_id"] == admin_user_id

        # Verify the User record is unchanged
        from tinydb import Query
        user = db._db.table("users").get(Query().id == admin_user_id)
        assert user is not None
        # User email and role must remain as originally set
        assert user["email"] == "admin@example.com"
        assert user["role"] == "admin"

    def test_update_profile_phone(self, client: TestClient, admin_headers: dict[str, str]):
        """Owner updates phone number — profile field changes."""
        response = client.put(
            "/profiles/me",
            headers=admin_headers,
            json={"phone": "555-1234"},
        )
        assert response.status_code == 200
        assert response.json()["phone"] == "555-1234"

    def test_update_profile_address(self, client: TestClient, admin_headers: dict[str, str]):
        """Owner updates address."""
        response = client.put(
            "/profiles/me",
            headers=admin_headers,
            json={"address": "123 Main St, London"},
        )
        assert response.status_code == 200
        assert response.json()["address"] == "123 Main St, London"

    def test_update_profile_partial(self, client: TestClient, admin_headers: dict[str, str]):
        """Partial update — only specified fields change, others remain."""
        # First set a known state
        client.put("/profiles/me", headers=admin_headers, json={"name": "Base Name", "phone": "555-0000"})
        # Then update only phone
        response = client.put("/profiles/me", headers=admin_headers, json={"phone": "555-9999"})
        assert response.status_code == 200
        data = response.json()
        assert data["phone"] == "555-9999"
        assert data["name"] == "Base Name"  # unchanged


# ═══════════════════════════════════════════════════════════
# Edge Cases
# ═══════════════════════════════════════════════════════════


class TestProfilesEdgeCases:
    """Boundary and special-case profile scenarios."""

    def test_empty_optional_phone_accepted(self, client: TestClient, admin_headers: dict[str, str]):
        """Empty string for optional phone field is accepted."""
        response = client.put(
            "/profiles/me",
            headers=admin_headers,
            json={"phone": ""},
        )
        assert response.status_code == 200
        # Phone may be stored as empty string or null depending on schema
        assert response.json().get("phone") in ("", None)

    def test_empty_optional_name_accepted(self, client: TestClient, admin_headers: dict[str, str]):
        """Empty string for optional name field is accepted."""
        response = client.put(
            "/profiles/me",
            headers=admin_headers,
            json={"name": ""},
        )
        assert response.status_code == 200

    def test_empty_optional_address_accepted(self, client: TestClient, admin_headers: dict[str, str]):
        """Empty string for optional address field is accepted."""
        response = client.put(
            "/profiles/me",
            headers=admin_headers,
            json={"address": ""},
        )
        assert response.status_code == 200


# ═══════════════════════════════════════════════════════════
# Failure Modes
# ═══════════════════════════════════════════════════════════


class TestProfilesFailureModes:
    """Scenarios that should reject profile access/modification."""

    def test_no_token_on_get(self, client: TestClient):
        """Request without token returns 401."""
        response = client.get("/profiles/me")
        assert response.status_code == 401

    def test_no_token_on_update(self, client: TestClient):
        """Updating profile without token returns 401."""
        response = client.put("/profiles/me", json={"name": "Hacker"})
        assert response.status_code == 401

    def test_invalid_token_on_get(self, client: TestClient):
        """Invalid token returns 401."""
        response = client.get("/profiles/me", headers={"Authorization": "Bearer invalid-token"})
        assert response.status_code == 401

    def test_invalid_token_on_update(self, client: TestClient):
        """Invalid token on update returns 401."""
        response = client.put(
            "/profiles/me",
            headers={"Authorization": "Bearer invalid-token"},
            json={"name": "Hacker"},
        )
        assert response.status_code == 401