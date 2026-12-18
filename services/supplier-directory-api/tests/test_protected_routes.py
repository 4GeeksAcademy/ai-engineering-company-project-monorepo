"""
Tests for protected route access rules across the Supplier Directory API.

Covers:
- Happy path: authenticated user accesses protected endpoints
- Edge cases: minimal permissions user, user accessing own resources
- Failure modes: missing/invalid/expired token, unauthorized access, admin-only routes
"""

from __future__ import annotations

import sys
from pathlib import Path
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from jose import jwt

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.auth.security import ALGORITHM, create_access_token
from src.common.settings import settings


# ═══════════════════════════════════════════════════════════
# Happy Path
# ═══════════════════════════════════════════════════════════


class TestProtectedRoutesHappyPath:
    """Authenticated users accessing protected endpoints."""

    def test_authenticated_user_accesses_auth_me(self, client: TestClient, admin_headers: dict[str, str]):
        """Authenticated user can access /auth/me."""
        response = client.get("/auth/me", headers=admin_headers)
        assert response.status_code == 200

    def test_authenticated_user_accesses_profile(self, client: TestClient, admin_headers: dict[str, str]):
        """Authenticated user can access /profiles/me."""
        response = client.get("/profiles/me", headers=admin_headers)
        assert response.status_code == 200

    def test_admin_accesses_user_list(self, client: TestClient, admin_headers: dict[str, str]):
        """Admin can access the user list."""
        response = client.get("/users", headers=admin_headers)
        assert response.status_code == 200

    def test_admin_accesses_supplier_list(self, client: TestClient, admin_headers: dict[str, str]):
        """Admin can list suppliers."""
        response = client.get("/suppliers", headers=admin_headers)
        assert response.status_code == 200


# ═══════════════════════════════════════════════════════════
# Edge Cases
# ═══════════════════════════════════════════════════════════


class TestProtectedRoutesEdgeCases:
    """Boundary permission scenarios."""

    def test_user_with_minimal_permissions_cannot_list_users(self, client: TestClient, user_headers: dict[str, str]):
        """A regular (non-admin) user cannot list all users."""
        response = client.get("/users", headers=user_headers)
        assert response.status_code == 403

    def test_user_cannot_create_suppliers(self, client: TestClient, user_headers: dict[str, str]):
        """A regular user cannot create suppliers."""
        response = client.post(
            "/suppliers",
            json={
                "name": "Test",
                "country": "USA",
                "categories": ["medical_supplies"],
                "monthly_rate": 100,
                "currency": "USD",
                "status": "active",
                "compliance_agreement": "BAA",
                "contract_renewal_date": "2027-01-01",
                "contact_email": "v@example.com",
            },
            headers=user_headers,
        )
        assert response.status_code == 403

    def test_user_accesses_own_account(self, client: TestClient, user_id: str, user_headers: dict[str, str]):
        """User can read their own account by id."""
        response = client.get(f"/users/{user_id}", headers=user_headers)
        assert response.status_code == 200

    def test_user_updates_own_profile(self, client: TestClient, user_headers: dict[str, str]):
        """User can update their own profile."""
        response = client.put("/profiles/me", headers=user_headers, json={"phone": "555-9999"})
        assert response.status_code == 200
        assert response.json()["phone"] == "555-9999"


# ═══════════════════════════════════════════════════════════
# Failure Modes
# ═══════════════════════════════════════════════════════════


class TestProtectedRoutesFailureModes:
    """Scenarios where access should be denied."""

    def test_missing_authentication_token(self, client: TestClient):
        """No token on a protected route returns 401."""
        response = client.get("/auth/me")
        assert response.status_code == 401

    def test_invalid_authentication_token(self, client: TestClient):
        """Invalid Bearer token returns 401."""
        response = client.get("/auth/me", headers={"Authorization": "Bearer invalid-token"})
        assert response.status_code == 401

    def test_expired_authentication_token(self, client: TestClient, admin_user_id: str):
        """Expired token returns 401."""
        expired = jwt.encode(
            {"sub": admin_user_id, "exp": datetime.now(timezone.utc) - timedelta(minutes=5)},
            settings.jwt_secret_key,
            algorithm=ALGORITHM,
        )
        response = client.get("/auth/me", headers={"Authorization": f"Bearer {expired}"})
        assert response.status_code == 401

    def test_no_token_on_supplier_endpoint(self, client: TestClient):
        """Missing token on supplier routes returns 401."""
        response = client.get("/suppliers")
        assert response.status_code == 401

    def test_user_cannot_access_another_users_account(self, client: TestClient, admin_user_id: str, user_headers: dict[str, str]):
        """Regular user cannot read another user's account."""
        response = client.get(f"/users/{admin_user_id}", headers=user_headers)
        assert response.status_code == 403

    def test_user_cannot_delete_another_user(self, client: TestClient, admin_user_id: str, user_headers: dict[str, str]):
        """Regular user cannot delete another user's account."""
        response = client.delete(f"/users/{admin_user_id}", headers=user_headers)
        assert response.status_code == 403

    def test_admin_cannot_delete_own_account(self, client: TestClient, admin_user_id: str, admin_headers: dict[str, str]):
        """Admin is prevented from deleting their own account."""
        response = client.delete(f"/users/{admin_user_id}", headers=admin_headers)
        assert response.status_code == 403