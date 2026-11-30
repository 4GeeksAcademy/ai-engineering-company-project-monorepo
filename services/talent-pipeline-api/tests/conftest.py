"""
Shared fixtures and helpers for the Talent Pipeline API test suite.
"""

from typing import Any, Generator

import pytest

from src.common.database import InMemoryDB, get_db, reset_db
from src.common.auth import hash_password
from src.recruitment.models import CandidateStatus, CandidateStage


# ── Fixtures ────────────────────────────────────────────────


@pytest.fixture(autouse=True)
def _reset_db() -> Generator[None, None, None]:
    """Reset the in-memory database before every test."""
    reset_db()
    yield


@pytest.fixture
def db() -> InMemoryDB:
    """Provide the shared database instance."""
    return get_db()


# ── Helper factories ────────────────────────────────────────


def make_user(
    db: InMemoryDB,
    email: str = "test@healthcore.com",
    password: str = "secret123",
    display_name: str = "Test User",
    role: str = "recruiter",
) -> dict[str, Any]:
    """Insert a user directly into the database (bypassing auth/service)."""
    return db.insert("users", {
        "email": email,
        "display_name": display_name,
        "role": role,
        "hashed_password": hash_password(password),
        "is_active": True,
    })


def make_position(
    db: InMemoryDB,
    title: str = "Software Engineer",
    department: str = "Engineering",
    description: str = "Build stuff",
    is_active: bool = True,
) -> dict[str, Any]:
    """Insert a position directly into the database."""
    return db.insert("positions", {
        "title": title,
        "department": department,
        "description": description,
        "is_active": is_active,
    })


def make_candidate(
    db: InMemoryDB,
    name: str = "Alice Smith",
    email: str = "alice@example.com",
    position_id: int | None = None,
    status: str = CandidateStatus.RECEIVED.value,
    stage: str = CandidateStage.PENDING.value,
) -> dict[str, Any]:
    """Insert a candidate directly into the database."""
    return db.insert("candidates", {
        "name": name,
        "email": email,
        "position_id": position_id,
        "phone": "(555) 123-4567",
        "referral_source": "LinkedIn",
        "status": status,
        "stage": stage,
    })


def make_note(
    db: InMemoryDB,
    candidate_id: int,
    content: str = "Test note",
    author: str = "Recruiter",
) -> dict[str, Any]:
    """Insert a note directly into the database."""
    return db.insert("notes", {
        "candidate_id": candidate_id,
        "content": content,
        "author": author,
    })
