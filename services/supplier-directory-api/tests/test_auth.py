"""Focused integration tests for identity and authorization behavior."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.app import app
from src.auth.security import create_access_token, get_current_user, require_admin
from src.common.database import db
from src.common.settings import settings

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_identity_tables():
    for table in ("users", "profiles", "suppliers"):
        for record in db.list_(table):
            db.delete(table, record["id"])
    app.dependency_overrides.clear()
    yield
    app.dependency_overrides.clear()


def test_registration_fails_closed_without_invitation_secret(monkeypatch):
    monkeypatch.setattr(settings, "registration_secret", "")
    response = client.post("/users", json={"email": "person@example.com", "password": "safe-password"})
    assert response.status_code == 503
    assert db.count("users") == 0


def test_registration_requires_secret_and_forces_user_role(monkeypatch):
    monkeypatch.setattr(settings, "registration_secret", "invite-only")
    payload = {
        "email": "  Person@Example.com ",
        "password": "safe-password",
        "role": "admin",
        "name": "Person",
    }
    assert client.post("/users", json=payload).status_code == 403
    assert db.count("users") == 0

    response = client.post("/users", json=payload, headers={"X-Registration-Secret": "invite-only"})
    assert response.status_code == 201
    assert response.json()["email"] == "person@example.com"
    assert response.json()["role"] == "user"


def test_login_token_and_identity_endpoint(monkeypatch):
    monkeypatch.setattr(settings, "registration_secret", "invite-only")
    monkeypatch.setattr(settings, "jwt_secret_key", "test-signing-key-that-is-long-enough-123")
    client.post(
        "/users",
        json={"email": "user@example.com", "password": "safe-password"},
        headers={"X-Registration-Secret": "invite-only"},
    )
    response = client.post("/auth/login", data={"username": "user@example.com", "password": "safe-password"})
    assert response.status_code == 200
    token = response.json()["access_token"]
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["role"] == "user"


def test_inactive_user_token_is_rejected(monkeypatch):
    monkeypatch.setattr(settings, "jwt_secret_key", "test-signing-key-that-is-long-enough-123")
    user = db.insert("users", {
        "identity_id": "inactive-id",
        "email": "inactive@example.com",
        "hashed_password": "unused",
        "is_active": False,
        "role": "admin",
    })
    # Repository identity lookups use identity_id, independent of the DB's integer key.
    token = create_access_token({"id": user["identity_id"]})
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_supplier_routes_require_auth_and_admin_for_writes():
    assert client.get("/suppliers").status_code == 401
    app.dependency_overrides[get_current_user] = lambda: {"id": "user-1", "role": "user"}
    response = client.post("/suppliers", json={
        "name": "Test supplier", "country": "USA", "categories": ["medical_supplies"],
        "monthly_rate": 10, "currency": "USD", "status": "active",
        "compliance_agreement": "BAA", "contract_renewal_date": "2027-01-01",
        "contact_email": "vendor@example.com", "notes": "",
    })
    assert response.status_code == 403
