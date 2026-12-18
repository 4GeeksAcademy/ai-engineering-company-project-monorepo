"""
API router for the Supplier Directory.

Endpoints
---------
GET    /suppliers              — List all suppliers (with optional filters)
POST   /suppliers              — Register a new supplier
GET    /suppliers/{id}         — Get supplier detail
PATCH  /suppliers/{id}         — Update supplier fields
POST   /suppliers/{id}/activate   — Activate a supplier
POST   /suppliers/{id}/suspend    — Suspend a supplier
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response
from typing import Any

from src.auth.security import get_current_user, require_admin

from src.common.exceptions import NotFoundError, ValidationError
from src.auth.security import get_current_user
from src.common.settings import settings
from src.suppliers.schemas import (
    SupplierCreate,
    SupplierListResponse,
    SupplierResponse,
    SupplierUpdate,
    VALID_CATEGORIES,
)
from src.suppliers.service import SuppliersService

router = APIRouter(
    prefix="/suppliers", tags=["suppliers"], dependencies=[Depends(get_current_user)]
)


# ── Dependency ──────────────────────────────────────────────


def get_service() -> SuppliersService:
    """Dependency that yields a fresh service instance."""
    service = SuppliersService()
    if settings.seed_on_startup:
        service.seed_if_empty()
    return service


# ── Endpoints ───────────────────────────────────────────────


@router.get("", response_model=SupplierListResponse)
def list_suppliers(
    country: str | None = Query(
        default=None, description="Filter by country: USA or UK"),
    category: str | None = Query(
        default=None, description="Filter by category slug"),
    status: str | None = Query(
        default=None, description="Filter by status: active or suspended"),
    service: SuppliersService = Depends(get_service),
    _user: dict[str, Any] = Depends(get_current_user),
):
    """List all suppliers with optional filters.

    Diane and Claire can filter by country to manage each market
    independently, and by category to quickly locate suppliers of a
    specific type.
    """
    suppliers = service.list_(
        country=country, category=category, status=status)
    return SupplierListResponse(
        suppliers=[_to_response(s) for s in suppliers],
        count=len(suppliers),
    )


@router.post("", response_model=SupplierResponse, status_code=201)
def create_supplier(
    data: SupplierCreate,
    service: SuppliersService = Depends(get_service),
    _admin: dict[str, Any] = Depends(require_admin),
):
    """Register a new supplier in the directory."""
    record = service.create(data)
    return _to_response(record)


@router.get("/{supplier_id}", response_model=SupplierResponse)
def get_supplier(
    supplier_id: int,
    service: SuppliersService = Depends(get_service),
    _user: dict[str, Any] = Depends(get_current_user),
):
    """Get full details for a single supplier."""
    record = service.get(supplier_id)
    return _to_response(record)


@router.patch("/{supplier_id}", response_model=SupplierResponse)
def update_supplier(
    supplier_id: int,
    data: SupplierUpdate,
    service: SuppliersService = Depends(get_service),
    _admin: dict[str, Any] = Depends(require_admin),
):
    """Update one or more fields on a supplier.

    If ``monthly_rate`` is changed, ``updated_at`` is automatically
    recorded for audit traceability (Claire's compliance requirement).
    """
    record = service.update(supplier_id, data)
    return _to_response(record)


@router.post("/{supplier_id}/activate", response_model=SupplierResponse)
def activate_supplier(
    supplier_id: int,
    service: SuppliersService = Depends(get_service),
    _admin: dict[str, Any] = Depends(require_admin),
):
    """Activate a supplier. Suspended suppliers are kept in the directory (history preserved)."""
    record = service.set_status(supplier_id, "active")
    return _to_response(record)


@router.post("/{supplier_id}/suspend", response_model=SupplierResponse)
def suspend_supplier(
    supplier_id: int,
    service: SuppliersService = Depends(get_service),
    _admin: dict[str, Any] = Depends(require_admin),
):
    """Suspend a supplier. Suppliers are never deleted — only suspended (audit requirement)."""
    record = service.set_status(supplier_id, "suspended")
    return _to_response(record)


@router.delete("/{supplier_id}", status_code=204)
def delete_supplier(
    supplier_id: int,
    service: SuppliersService = Depends(get_service),
    _admin: dict[str, Any] = Depends(require_admin),
):
    """Permanently delete a supplier. Admin only. Use with caution — audit history is lost."""
    service.delete(supplier_id)
    return Response(status_code=204)


# ── Internal helpers ───────────────────────────────────────


def _to_response(record: dict) -> SupplierResponse:
    """Convert an internal record dict to a SupplierResponse."""
    return SupplierResponse(**record)
