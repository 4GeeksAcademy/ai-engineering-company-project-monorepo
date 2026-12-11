"""
Service layer for suppliers.

Encapsulates all business rules:
- Currency must match country
- Rate updates record updated_at
- Suspension preserves history (no hard delete)
- Validation of status transitions
"""

from __future__ import annotations

from datetime import datetime, timezone

from src.common.exceptions import NotFoundError, ValidationError
from src.suppliers.repository import SuppliersRepository
from src.suppliers.schemas import (
    COUNTRY_CURRENCY_MAP,
    SupplierCreate,
    SupplierUpdate,
)
from src.suppliers.seeder import seed_if_empty


# ── Helpers ─────────────────────────────────────────────────


def _now_iso() -> str:
    """Return the current UTC timestamp as an ISO 8601 string with microsecond precision."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


# ── Service class ───────────────────────────────────────────


class SuppliersService:
    """Business-logic layer for supplier operations."""

    def __init__(self) -> None:
        self.repo = SuppliersRepository()

    # ── Seeding ─────────────────────────────────────────────

    def seed_if_empty(self) -> int:
        """Seed initial suppliers if the table is empty. Returns count seeded."""
        return seed_if_empty(self.repo, _now_iso)

    # ── Create ──────────────────────────────────────────────

    def create(self, data: SupplierCreate) -> dict:
        """Register a new supplier with validated data."""
        now = _now_iso()
        record = data.model_dump()
        record["updated_at"] = now
        record["created_at"] = now
        return self.repo.create(record)

    # ── Get ─────────────────────────────────────────────────

    def get(self, supplier_id: int) -> dict:
        """Retrieve a supplier by id."""
        supplier = self.repo.get(supplier_id)
        if supplier is None:
            raise NotFoundError("Supplier", supplier_id)
        return supplier

    # ── List with filters ───────────────────────────────────

    def list_(
        self,
        country: str | None = None,
        category: str | None = None,
        status: str | None = None,
    ) -> list[dict]:
        """List suppliers with optional filters."""
        suppliers = self.repo.list_all()

        if country:
            suppliers = [s for s in suppliers if s.get("country") == country]
        if category:
            suppliers = [
                s for s in suppliers
                if category in s.get("categories", [])
            ]
        if status:
            suppliers = [s for s in suppliers if s.get("status") == status]

        return suppliers

    # ── Update ──────────────────────────────────────────────

    def update(self, supplier_id: int, data: SupplierUpdate) -> dict:
        """Update a supplier's fields. Records updated_at on rate changes."""
        existing = self.get(supplier_id)

        # Build the updates dict from non-None fields
        updates = {}
        for field_name, value in data.model_dump(exclude_none=True).items():
            updates[field_name] = value

        if not updates:
            return existing  # Nothing to change

        # If monthly_rate or status is changing, record updated_at for audit trail
        if "monthly_rate" in updates or "status" in updates:
            updates["updated_at"] = _now_iso()

        # Validate country/currency consistency if both are being updated
        country = updates.get("country", existing.get("country"))
        currency = updates.get("currency", existing.get("currency"))
        if country and currency:
            expected = COUNTRY_CURRENCY_MAP.get(country)
            if expected and currency != expected:
                raise ValidationError(
                    f"Currency must be '{expected}' for country '{country}', "
                    f"got '{currency}'.",
                    field="currency",
                )

        updated = self.repo.update(supplier_id, updates)
        if updated is None:
            raise NotFoundError("Supplier", supplier_id)
        return updated

    # ── Activate / Suspend ──────────────────────────────────

    def set_status(self, supplier_id: int, status: str) -> dict:
        """Activate or suspend a supplier. Preserves history (no delete)."""
        if status not in ("active", "suspended"):
            raise ValidationError(
                "Status must be 'active' or 'suspended'.", field="status"
            )
        existing = self.get(supplier_id)
        if existing["status"] == status:
            return existing  # No change needed

        now = _now_iso()
        updates = {"status": status, "updated_at": now}
        updated = self.repo.update(supplier_id, updates)
        if updated is None:
            raise NotFoundError("Supplier", supplier_id)
        return updated

    # ── Delete (hard) — kept for admin, but not exposed via API ──

    def delete(self, supplier_id: int) -> None:
        """Permanently delete a supplier."""
        existed = self.repo.delete(supplier_id)
        if not existed:
            raise NotFoundError("Supplier", supplier_id)