"""
In-memory data store with thread-safe concurrent access.

HealthCore-specific requirement: Multiple HR staff may update the same records
simultaneously. This store uses a threading.Lock to serialise writes and
preserve data integrity until a proper RDBMS is introduced.

Future migration path:
  ┌──────────────┐     ┌──────────────────┐     ┌───────────────┐
  │ InMemoryDB   │ ──► │ Repository       │ ──► │ PostgreSQL    │
  │ (current)    │     │ (abstraction)    │     │ (production)  │
  └──────────────┘     └──────────────────┘     └───────────────┘

The Repository layer insulates all callers from storage internals,
so swapping the backend requires zero changes to Service or API layers.
"""

import threading
import time
from typing import Any


_NOT_FOUND = object()


class InMemoryDB:
    """Thread-safe in-memory key-value store with auto-increment IDs."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._sequences: dict[str, int] = {}
        self._tables: dict[str, dict[int, dict[str, Any]]] = {}

    # ── Sequences (auto-increment IDs) ──────────────────────

    def _next_id(self, table: str) -> int:
        """Atomically increment and return the next ID for *table*."""
        self._sequences.setdefault(table, 0)
        self._sequences[table] += 1
        return self._sequences[table]

    # ── CRUD helpers ────────────────────────────────────────

    def insert(self, table: str, record: dict[str, Any]) -> dict[str, Any]:
        """
        Insert *record* into *table*, assigning a new auto-increment ID.
        Returns a copy of the record with the ``id`` field populated.
        """
        with self._lock:
            if table not in self._tables:
                self._tables[table] = {}
            record_id = self._next_id(table)
            stamped = {"id": record_id, "created_at": time.time(), **record}
            self._tables[table][record_id] = dict(stamped)
            return dict(stamped)

    def get(self, table: str, record_id: int) -> dict[str, Any] | None:
        """Fetch a single record by ID, or ``None`` if not found."""
        with self._lock:
            row = self._tables.get(table, {}).get(record_id, _NOT_FOUND)
            return dict(row) if row is not _NOT_FOUND else None

    def list_all(self, table: str) -> list[dict[str, Any]]:
        """Return all records in *table* as a shallow-copied list."""
        with self._lock:
            return [dict(row) for row in self._tables.get(table, {}).values()]

    def update(self, table: str, record_id: int, record: dict[str, Any]) -> dict[str, Any] | None:
        """
        Replace the existing row at *record_id* with *record*.
        The ``id`` and ``created_at`` fields are preserved from the original.
        Returns the updated record, or ``None`` if *record_id* does not exist.
        """
        with self._lock:
            table_data = self._tables.get(table, {})
            existing = table_data.get(record_id, _NOT_FOUND)
            if existing is _NOT_FOUND:
                return None
            # Preserve immutable fields
            merged = {
                "id": existing["id"],
                "created_at": existing["created_at"],
                **record,
                "updated_at": time.time(),
            }
            table_data[record_id] = dict(merged)
            return dict(merged)

    def partial_update(
        self, table: str, record_id: int, updates: dict[str, Any]
    ) -> dict[str, Any] | None:
        """
        Merge *updates* into the existing record at *record_id*.
        Returns the updated record, or ``None`` if not found.
        """
        with self._lock:
            table_data = self._tables.get(table, {})
            existing = table_data.get(record_id, _NOT_FOUND)
            if existing is _NOT_FOUND:
                return None
            existing.update(updates, updated_at=time.time())
            return dict(existing)

    def delete(self, table: str, record_id: int) -> bool:
        """Delete the record at *record_id*. Returns ``True`` if a row was removed."""
        with self._lock:
            table_data = self._tables.get(table, {})
            if record_id in table_data:
                del table_data[record_id]
                return True
            return False

    def clear(self, table: str) -> None:
        """Remove all records from *table* (useful for testing)."""
        with self._lock:
            self._tables[table] = {}


# ── Singleton ───────────────────────────────────────────────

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
