"""
Thread-safe in-memory database for the Supplier Directory API.

Supports auto-increment IDs and timestamped records.
Designed as a lightweight store — swaps to PostgreSQL when needed.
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

    # ── Table management ────────────────────────────────────

    def _ensure_table(self, table: str) -> None:
        if table not in self._tables:
            self._tables[table] = {}

    def _next_id(self, table: str) -> int:
        self._sequences.setdefault(table, 0)
        self._sequences[table] += 1
        return self._sequences[table]

    # ── CRUD operations ─────────────────────────────────────

    def insert(self, table: str, record: dict[str, Any]) -> dict[str, Any]:
        """Insert a new record. Returns the record with its assigned id."""
        with self._lock:
            self._ensure_table(table)
            record_id = self._next_id(table)
            record["id"] = record_id
            self._tables[table][record_id] = dict(record)
            return dict(self._tables[table][record_id])

    def get(self, table: str, record_id: int) -> dict[str, Any] | None:
        """Retrieve a record by id, or None if not found."""
        with self._lock:
            self._ensure_table(table)
            row = self._tables[table].get(record_id, _NOT_FOUND)
            return dict(row) if row is not _NOT_FOUND else None

    def list_(self, table: str) -> list[dict[str, Any]]:
        """Return all records in a table."""
        with self._lock:
            self._ensure_table(table)
            return [dict(row) for row in self._tables[table].values()]

    def update(self, table: str, record_id: int, updates: dict[str, Any]) -> dict[str, Any] | None:
        """Update a record in-place. Returns the updated record or None."""
        with self._lock:
            self._ensure_table(table)
            existing = self._tables[table].get(record_id, _NOT_FOUND)
            if existing is _NOT_FOUND:
                return None
            existing.update(updates)
            return dict(existing)

    def delete(self, table: str, record_id: int) -> bool:
        """Delete a record. Returns True if it existed."""
        with self._lock:
            self._ensure_table(table)
            if record_id in self._tables[table]:
                del self._tables[table][record_id]
                return True
            return False

    def count(self, table: str) -> int:
        """Return the number of records in a table."""
        with self._lock:
            self._ensure_table(table)
            return len(self._tables[table])


# ── Singleton (module-level) instance ───────────────────────

db = InMemoryDB()