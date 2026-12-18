"""
SQLModel engine and session dependency for the inventory database.

TinyDB remains the store for user/auth data. All inventory entities live
in Supabase PostgreSQL via SQLModel.
"""

from __future__ import annotations

from collections.abc import Generator

from sqlmodel import Session, SQLModel, create_engine

from src.common.settings import settings

# ── Engine ──────────────────────────────────────────────────

_engine: object | None = None


def _get_engine():
    """Return a lazily-created SQLModel engine for Supabase PostgreSQL."""
    global _engine
    if _engine is None:
        url = settings.database_url
        if not url:
            raise RuntimeError(
                "DATABASE_URL is not configured. "
                "Set the DATABASE_URL environment variable to a valid Supabase PostgreSQL connection string."
            )
        _engine = create_engine(url, pool_pre_ping=True, echo=settings.db_echo)
    return _engine


def create_tables() -> None:
    """Create all SQLModel tables in the database.

    Called once at application startup. For production use, consider
    Alembic migrations instead.
    """
    # Import models so they are registered with SQLModel.metadata
    from src.inventory import models  # noqa: F401

    SQLModel.metadata.create_all(_get_engine())


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields one SQLModel session per request.

    The session is automatically closed (and returned to the pool) when
    the request finishes.
    """
    session = Session(_get_engine())
    try:
        yield session
    finally:
        session.close()
