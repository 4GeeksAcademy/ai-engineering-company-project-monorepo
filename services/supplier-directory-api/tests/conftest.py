"""
Shared pytest fixtures for the Supplier Directory API test suite.

Provides:
- Isolated TinyDB per test module via ``tmp_path``
- A bootstrap admin user with valid auth headers
- Helper utilities to create users, get tokens, etc.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Generator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from passlib.hash import pbkdf2_sha256 as _hasher
from tinydb import TinyDB

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.app import app
from src.auth.models import Profile, User
from src.auth.security import create_access_token
from src.common.database import db
from src.common.settings import settings


@pytest.fixture(autouse=True)
def _isolated_db(tmp_path: Path) -> Generator[None, None, None]:
    """Replace the global TinyDB with a temporary file, restored after the test."""
    original_db = db._db
    test_db = TinyDB(str(tmp_path / "test_suppliers.json"))
    db._db = test_db
    yield
    test_db.close()
    db._db = original_db


@pytest.fixture(autouse=True)
def _configure_settings() -> Generator[None, None, None]:
    """Set deterministic auth settings for every test."""
    original_jwt = settings.jwt_secret_key
    original_reg = settings.registration_secret
    original_expire = settings.access_token_expire_minutes
    settings.jwt_secret_key = "test-secret-key-with-more-than-32-characters!!"
    settings.access_token_expire_minutes = 30
    settings.registration_secret = ""
    yield
    settings.jwt_secret_key = original_jwt
    settings.registration_secret = original_reg
    settings.access_token_expire_minutes = original_expire


@pytest.fixture
def admin_user_id() -> str:
    """Create and return the id of a bootstrap admin user."""
    user_id = str(uuid4())
    admin_user = User(
        id=user_id,
        email="admin@example.com",
        hashed_password=_hasher.hash("admin-password-123"),
        role="admin",
        is_active=True,
    ).model_dump(mode="json")
    db._db.table("users").insert(admin_user)
    profile = Profile(
        id=str(uuid4()), user_id=user_id, name="Test Admin",
    ).model_dump()
    db._db.table("profiles").insert(profile)
    return user_id


@pytest.fixture
def admin_headers(admin_user_id: str) -> dict[str, str]:
    """Return Authorization headers for the bootstrap admin."""
    token = create_access_token(admin_user_id)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def client() -> TestClient:
    """Return a FastAPI TestClient."""
    return TestClient(app)


@pytest.fixture
def user_id() -> str:
    """Create and return the id of a regular (non-admin) user."""
    user_id = str(uuid4())
    regular_user = User(
        id=user_id,
        email="user@example.com",
        hashed_password=_hasher.hash("user-password-123"),
        role="user",
        is_active=True,
    ).model_dump(mode="json")
    db._db.table("users").insert(regular_user)
    profile = Profile(
        id=str(uuid4()), user_id=user_id, name="Test User",
    ).model_dump()
    db._db.table("profiles").insert(profile)
    return user_id


@pytest.fixture
def user_headers(user_id: str) -> dict[str, str]:
    """Return Authorization headers for a regular user."""
    token = create_access_token(user_id)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def inactive_user_id() -> str:
    """Create and return the id of an inactive user."""
    user_id = str(uuid4())
    inactive_user = User(
        id=user_id,
        email="inactive@example.com",
        hashed_password=_hasher.hash("inactive-password-123"),
        role="user",
        is_active=False,
    ).model_dump(mode="json")
    db._db.table("users").insert(inactive_user)
    return user_id


@pytest.fixture(autouse=True)
def _clear_dependency_overrides() -> Generator[None, None, None]:
    """Ensure dependency overrides are cleared before and after each test."""
    app.dependency_overrides.clear()
    yield
    app.dependency_overrides.clear()


