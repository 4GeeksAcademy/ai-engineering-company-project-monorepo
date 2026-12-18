"""
Tests for token validation and the /auth/validate and /auth/me endpoints.

Covers:
- Happy path: valid token returns user info
- Edge cases: token near expiration, multiple tokens, optional claims
- Failure modes: expired token, malformed token, invalid signature, missing token, deleted user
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
from src.common.database import db
from src.common.settings import settings


# ═══════════════════════════════════════════════════════════
# Happy Path
# ═══════════════════════════════════════════════════════════


class TestTokenHappyPath:
    """Valid token scenarios."""

    def test_valid_token_returns_user(self, client: TestClient, admin_user_id: str):
        """A valid token returns the authenticated user from /auth/me."""
        token = create_access_token(admin_user_id)
        response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == admin_user_id
        assert data["email"] == "admin@example.com"

    def test_valid_token_returns_user_from_validate(self, client: TestClient, admin_headers: dict[str, str], admin_user_id: str):
        """Internal validate endpoint returns identity when service token matches."""
        settings.identity_service_token = "test-service-token"
        response = client.get(
            "/auth/validate",
            headers={**admin_headers, "X-Identity-Service-Token": "test-service-token"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == admin_user_id

    def test_multiple_valid_tokens_for_same_user(self, client: TestClient, admin_user_id: str):
        """Multiple tokens issued to the same user are all valid."""
        token1 = create_access_token(admin_user_id)
        token2 = create_access_token(admin_user_id)
        resp1 = client.get("/auth/me", headers={"Authorization": f"Bearer {token1}"})
        resp2 = client.get("/auth/me", headers={"Authorization": f"Bearer {token2}"})
        assert resp1.status_code == 200
        assert resp2.status_code == 200
        assert resp1.json()["id"] == resp2.json()["id"] == admin_user_id

    def test_token_returns_profile(self, client: TestClient, admin_user_id: str):
        """Authenticated user can also access profile."""
        token = create_access_token(admin_user_id)
        response = client.get("/profiles/me", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200
        assert response.json()["user_id"] == admin_user_id


# ═══════════════════════════════════════════════════════════
# Edge Cases
# ═══════════════════════════════════════════════════════════


class TestTokenEdgeCases:
    """Boundary token scenarios."""

    def test_token_near_expiration(self, client: TestClient, admin_user_id: str):
        """Token created just short of expiry is still valid."""
        settings.access_token_expire_minutes = 1
        token = create_access_token(admin_user_id)
        response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200


# ═══════════════════════════════════════════════════════════
# Failure Modes
# ═══════════════════════════════════════════════════════════


class TestTokenFailureModes:
    """Scenarios that should reject token usage."""

    def test_expired_token(self, client: TestClient, admin_user_id: str):
        """An expired token is rejected with 401."""
        expired_token = jwt.encode(
            {"sub": admin_user_id, "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
            settings.jwt_secret_key,
            algorithm=ALGORITHM,
        )
        response = client.get("/auth/me", headers={"Authorization": f"Bearer {expired_token}"})
        assert response.status_code == 401

    def test_malformed_token(self, client: TestClient):
        """A token that is not valid JWT is rejected."""
        response = client.get("/auth/me", headers={"Authorization": "Bearer not-a-jwt"})
        assert response.status_code == 401

    def test_invalid_signature(self, client: TestClient, admin_user_id: str):
        """Token signed with a different key is rejected."""
        wrong_key_token = jwt.encode(
            {"sub": admin_user_id, "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
            "different-secret-key-that-is-long-enough-for-testing!!",
            algorithm=ALGORITHM,
        )
        response = client.get("/auth/me", headers={"Authorization": f"Bearer {wrong_key_token}"})
        assert response.status_code == 401

    def test_missing_token(self, client: TestClient):
        """No Authorization header returns 401."""
        response = client.get("/auth/me")
        assert response.status_code == 401

    def test_empty_bearer_token(self, client: TestClient):
        """Empty Bearer token returns 401."""
        response = client.get("/auth/me", headers={"Authorization": "Bearer "})
        assert response.status_code == 401

    def test_token_for_deleted_user(self, client: TestClient, admin_user_id: str):
        """Token issued for a user that was later deleted is rejected."""
        token = create_access_token(admin_user_id)
        # Delete the user
        from src.auth.service import delete_user
        delete_user(admin_user_id)
        response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 401