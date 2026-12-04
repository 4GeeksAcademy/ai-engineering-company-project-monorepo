"""
Persistent file-based database for the Supplier Directory API using TinyDB.

Supports auto-increment IDs (via TinyDB's doc_id) and timestamped records.
Thread-safe and durable — survives application restarts.
"""

from __future__ import annotations

import threading
import os
import threading
from pathlib import Path
from typing import Any

from tinydb import TinyDB


# ── Database initialization ─────────────────────────────────

def _get_db_path() -> Path:
    """Resolve the database file from config or use the service-root default."""
    configured_path = os.getenv("SUPPLIER_DB_PATH")
    if configured_path:
        db_path = Path(configured_path).expanduser().resolve()
    else:
        db_path = Path(__file__).resolve().parents[2] / "supplier_directory.json"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return db_path


class TinyDBWrapper:
    """Thread-safe wrapper around TinyDB for the Supplier Directory API."""

    def __init__(self, db_path: Path | str | None = None) -> None:
        """Open TinyDB, optionally at an explicit path (useful for isolated tests)."""
        self._lock = threading.Lock()
        self._db_path = Path(db_path).expanduser().resolve() if db_path is not None else _get_db_path()
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._db = TinyDB(str(self._db_path))

    # ── CRUD operations ─────────────────────────────────────

    def insert(self, table: str, record: dict[str, Any]) -> dict[str, Any]:
        """Insert a new record. Returns the record with its assigned id."""
        with self._lock:
            tbl = self._db.table(table)
            doc_id = tbl.insert(record)
            # Fetch the inserted record to include the id field
            inserted = tbl.get(doc_id=doc_id)
            if inserted:
                inserted["id"] = doc_id
            return inserted or {**record, "id": doc_id}

    def get(self, table: str, record_id: int) -> dict[str, Any] | None:
        """Retrieve a record by id, or None if not found."""
        with self._lock:
            tbl = self._db.table(table)
            doc = tbl.get(doc_id=record_id)
            if doc:
                doc["id"] = record_id
            return doc

    def list_(self, table: str) -> list[dict[str, Any]]:
        """Return all records in a table."""
        with self._lock:
            tbl = self._db.table(table)
            docs = tbl.all()
            # Add the doc_id as "id" field for each document
            for doc in docs:
                doc["id"] = doc.doc_id
            return docs

    def update(self, table: str, record_id: int, updates: dict[str, Any]) -> dict[str, Any] | None:
        """Update a record in-place. Returns the updated record or None."""
        with self._lock:
            tbl = self._db.table(table)
            existing = tbl.get(doc_id=record_id)
            if existing is None:
                return None
            # Create updated document by merging existing and updates
            updated_doc = {**existing, **updates}
            # Update the document in TinyDB
            tbl.update(updated_doc, doc_ids=[record_id])
            # Fetch the updated document to confirm
            updated = tbl.get(doc_id=record_id)
            if updated:
                updated["id"] = record_id
            return updated

    def close(self) -> None:
        """Close the TinyDB handle."""
        with self._lock:
            self._db.close()

    def delete(self, table: str, record_id: int) -> bool:
        """Delete a record. Returns True if it existed."""
        with self._lock:
            tbl = self._db.table(table)
            existing = tbl.get(doc_id=record_id)
            if existing is None:
                return False
            tbl.remove(doc_ids=[record_id])
            return True

    def count(self, table: str) -> int:
        """Return the number of records in a table."""
        with self._lock:
            tbl = self._db.table(table)
            return len(tbl)

# ── Singleton (module-level) instance ───────────────────────

db = TinyDBWrapper()
