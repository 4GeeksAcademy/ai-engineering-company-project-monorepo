"""
Repository layer for suppliers.

Abstracts data access behind a simple interface. Currently backed by
TinyDB file persistence — swapping to another database requires no
changes to the service or API layers.
"""

from __future__ import annotations

from src.common.database import db

TABLE = "suppliers"


class SuppliersRepository:
    """Data-access layer for supplier records."""

    # ── CRUD ────────────────────────────────────────────────

    @staticmethod
    def create(data: dict) -> dict:
        """Insert a new supplier. Returns the stored record with id."""
        return db.insert(TABLE, data)

    @staticmethod
    def get(supplier_id: int) -> dict | None:
        """Retrieve a supplier by id."""
        return db.get(TABLE, supplier_id)

    @staticmethod
    def list_all() -> list[dict]:
        """Return all suppliers (including suspended)."""
        return db.list_(TABLE)

    @staticmethod
    def update(supplier_id: int, updates: dict) -> dict | None:
        """Update a supplier in-place. Returns updated record or None."""
        return db.update(TABLE, supplier_id, updates)

    @staticmethod
    def delete(supplier_id: int) -> bool:
        """Hard-delete a supplier. Returns True if it existed."""
        return db.delete(TABLE, supplier_id)

    @staticmethod
    def count() -> int:
        """Return the total number of suppliers."""
        return db.count(TABLE)