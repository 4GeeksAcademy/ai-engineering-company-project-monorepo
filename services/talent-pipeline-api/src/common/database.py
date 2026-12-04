"""
Database access layer -- dual-mode (in-memory + PostgreSQL).

``InMemoryDB`` is the default lightweight store for development and testing.
When ``DATABASE_URL`` is set in the environment, ``AsyncEngine`` provides
SQLAlchemy async access to PostgreSQL.

HealthCore requirement: Multiple HR staff may update the same records
simultaneously. Both stores enforce concurrent-safe writes.

The Repository layer insulates all callers from storage internals,
so swapping the backend requires zero changes to Service or API layers.
"""

import threading
import time
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.common.settings import settings

# =============================================================================
# PostgreSQL engine (async)
# =============================================================================

_async_engine = None
_async_session_factory = None


def get_async_engine():
    """Return the async SQLAlchemy engine (initialised from DATABASE_URL)."""
    global _async_engine  # noqa: PLW0603
    if _async_engine is None and settings.database_url:
        url = settings.database_url
        if url.startswith("postgresql://") and "+asyncpg" not in url:
            url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
        _async_engine = create_async_engine(url, echo=False, pool_pre_ping=True)
    return _async_engine


def get_async_session_factory():
    """Return an ``async_sessionmaker`` bound to the engine."""
    global _async_session_factory  # noqa: PLW0603
    engine = get_async_engine()
    if engine and _async_session_factory is None:
        _async_session_factory = async_sessionmaker(
            engine, class_=AsyncSession, expire_on_commit=False
        )
    return _async_session_factory


async def get_async_session() -> AsyncSession:
    """Dependency that yields an async database session."""
    factory = get_async_session_factory()
    if factory is None:
        raise RuntimeError("DATABASE_URL is not configured")
    async with factory() as session:
        yield session


def is_postgres_configured() -> bool:
    """Return ``True`` if a PostgreSQL connection string is set."""
    return bool(settings.database_url)


# =============================================================================
# In-memory store (fallback / development)
# =============================================================================

_NOT_FOUND = object()


class InMemoryDB:
    """Thread-safe in-memory key-value store with auto-increment IDs."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._sequences: dict[str, int] = {}
        self._tables: dict[str, dict[int, dict[str, Any]]] = {}

    def _next_id(self, table: str) -> int:
        self._sequences.setdefault(table, 0)
        self._sequences[table] += 1
        return self._sequences[table]

    def insert(self, table: str, record: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            if table not in self._tables:
                self._tables[table] = {}
            record_id = self._next_id(table)
            stamped = {"id": record_id, "created_at": time.time(), **record}
            self._tables[table][record_id] = dict(stamped)
            return dict(stamped)

    def get(self, table: str, record_id: int) -> dict[str, Any] | None:
        with self._lock:
            row = self._tables.get(table, {}).get(record_id, _NOT_FOUND)
            return dict(row) if row is not _NOT_FOUND else None

    def list_all(self, table: str) -> list[dict[str, Any]]:
        with self._lock:
            return [dict(row) for row in self._tables.get(table, {}).values()]

    def update(self, table: str, record_id: int, record: dict[str, Any]) -> dict[str, Any] | None:
        with self._lock:
            table_data = self._tables.get(table, {})
            existing = table_data.get(record_id, _NOT_FOUND)
            if existing is _NOT_FOUND:
                return None
            merged = {
                "id": existing["id"],
                "created_at": existing["created_at"],
                **record,
                "updated_at": time.time(),
            }
            table_data[record_id] = dict(merged)
            return dict(merged)

    def partial_update(self, table: str, record_id: int, updates: dict[str, Any]) -> dict[str, Any] | None:
        with self._lock:
            table_data = self._tables.get(table, {})
            existing = table_data.get(record_id, _NOT_FOUND)
            if existing is _NOT_FOUND:
                return None
            merged = dict(existing)
            merged.update(updates)
            merged["updated_at"] = time.time()
            table_data[record_id] = dict(merged)
            return dict(merged)

    def delete(self, table: str, record_id: int) -> bool:
        with self._lock:
            table_data = self._tables.get(table, {})
            if record_id in table_data:
                del table_data[record_id]
                return True
            return False

    def clear(self, table: str) -> None:
        with self._lock:
            self._tables[table] = {}


# =============================================================================
# Singleton
# =============================================================================

_db: InMemoryDB | None = None


def get_db() -> InMemoryDB:
    """Return the application-wide database singleton."""
    global _db  # noqa: PLW0603
    if _db is None:
        _db = InMemoryDB()
    return _db


def reset_db() -> None:
    """Reset the singleton (use in tests only)."""
    global _db  # noqa: PLW0603
    _db = None