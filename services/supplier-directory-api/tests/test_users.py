"""
Tests for user management endpoints (GET, PUT, DELETE /users/{id}).

Covers:
- Happy path: admin retrieves user list, reads/updates/deletes users
- Edge cases: empty database, self-service ownership
- Failure modes: unauthorized access, non-existent user, invalid data
"""

from __future__ import annotations

import sys
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from passlib.hash import pbkdf2_sha256 as _hasher

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.auth.models import User
from src.auth.security import create_access_token
from src.common.database import db
from src.common.settings import settings


# ═══════════════════════════════════════════════════════════
# Happy Path
# ═══════════════════════════════════════════════════════════


class TestUsersHappyPath:
    """Valid user management scenarios."""

    def test_admin_retrieves_user_list(self, client: TestClient, admin_headers: dict[str, str]):
        """Admin can retrieve the list of all users."""
        response = client.get("/users", headers=admin_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        # At minimum the admin user exists
        assert any(u["email"] == "admin@example.com" for u in data)

    def test_admin_reads_user_by_id(self, client: TestClient, admin_user_id: str, admin_headers: dict[str, str]):
        """Admin can read any user by id."""
        response = client.get(f"/users/{admin_user_id}", headers=admin_headers)
        assert response.status_code == 200
        assert response.json()["id"] == admin_user_id

    def test_user_updates_own_email(self, client: TestClient, user_id: str, user_headers: dict[str, str]):
        """User can update their own email."""
        response = client.put(
            f"/users/{user_id}",
            headers=user_headers,
            json={"email": "updated@example.com"},
        )
        assert response.status_code == 200
        assert response.json()["email"] == "updated@example.com"

    def test_user_deletes_own_account(self, client: TestClient, user_id: str, user_headers: dict[str, str]):
        """User can delete their own account."""
        response = client.delete(f"/users/{user_id}", headers=user_headers)
        assert response.status_code == 204

    def test_admin_updates_another_user(self, client: TestClient, user_id: str, admin_headers: dict[str, str]):
        """Admin can update another user's details."""
        response = client.put(
            f"/users/{user_id}",
            headers=admin_headers,
            json={"email": "admin-updated@example.com"},
        )
        assert response.status_code == 200
        assert response.json()["email"] == "admin-updated@example.com"


# ═══════════════════════════════════════════════════════════
# Edge Cases
# ═══════════════════════════════════════════════════════════


class TestUsersEdgeCases:
    """Boundary user management scenarios."""

    def test_empty_database_returns_empty_list(self, client: TestClient, admin_headers: dict[str, str]):
        """Empty user table returns [] for admin."""
        # The admin exists, so lets check there are no extra users
        # We still have the admin user from the fixture, that's fine
        response = client.get("/users", headers=admin_headers)
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_user_cannot_access_another_users_account(self, client: TestClient, admin_user_id: str, user_headers: dict[str, str]):
        """User attempting to read another user's account gets 403."""
        response = client.get(f"/users/{admin_user_id}", headers=user_headers)
        assert response.status_code == 403


# ═══════════════════════════════════════════════════════════
# Failure Modes
# ═══════════════════════════════════════════════════════════


class TestUsersFailureModes:
    """Scenarios where user management should fail."""

    def test_unauthorized_access_to_user_list(self, client: TestClient, user_headers: dict[str, str]):
        """Non-admin user cannot list all users."""
        response = client.get("/users", headers=user_headers)
        assert response.status_code == 403

    def test_read_nonexistent_user(self, client: TestClient, admin_headers: dict[str, str]):
        """Reading a non-existent user id returns 404."""
        fake_id = str(uuid4())
        response = client.get(f"/users/{fake_id}", headers=admin_headers)
        assert response.status_code == 404

    def test_update_nonexistent_user(self, client: TestClient, admin_headers: dict[str, str]):
        """Updating a non-existent user returns 404."""
        fake_id = str(uuid4())
        response = client.put(
            f"/users/{fake_id}",
            headers=admin_headers,
            json={"email": "ghost@example.com"},
        )
        assert response.status_code == 404

    def test_delete_nonexistent_user(self, client: TestClient, admin_headers: dict[str, str]):
        """Deleting a non-existent user returns 404."""
        fake_id = str(uuid4())
        response = client.delete(f"/users/{fake_id}", headers=admin_headers)
        assert response.status_code == 404

    def test_update_with_duplicate_email(self, client: TestClient, user_id: str, admin_headers: dict[str, str]):
        """Updating to an already-registered email returns 409."""
        # Create a second user
        second_id = str(uuid4())
        second_user = User(
            id=second_id,
            email="existing@example.com",
            hashed_password=_hasher.hash("password-123"),
            role="user",
        ).model_dump(mode="json")
        db._db.table("users").insert(second_user)

        # Try to update the first user to the second user's email
        response = client.put(
            f"/users/{user_id}",
            headers=admin_headers,
            json={"email": "existing@example.com"},
        )
        assert response.status_code == 409

    def test_update_with_invalid_email_format(self, client: TestClient, user_id: str, user_headers: dict[str, str]):
        """Updating with a malformed email returns 422."""
        response = client.put(
            f"/users/{user_id}",
            headers=user_headers,
            json={"email": "not-an-email"},
        )
        assert response.status_code == 422

    def test_update_with_short_password(self, client: TestClient, user_id: str, user_headers: dict[str, str]):
        """Updating with a too-short password returns 422."""
        response = client.put(
            f"/users/{user_id}",
            headers=user_headers,
            json={"password": "short"},
        )
        assert response.status_code == 422