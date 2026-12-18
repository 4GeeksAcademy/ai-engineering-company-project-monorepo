"""
FastAPI router for Inventory Management.

All inventory endpoints are mounted under ``/inventory``.

Authentication:
  - Write endpoints (create supply, inbound, outbound) require a valid
    Bearer JWT from the Supplier Directory auth system.
  - GET endpoints are public (per HealthCore BRIEFING defaults).

Stock computation:
  - ``current_stock`` is always computed as SUM(inbound) - SUM(outbound).
  - There is no direct stock-mutation endpoint.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlmodel import Session

from src.auth.security import get_current_user
from src.inventory.database import get_db
from src.inventory.schemas import (
    InboundShipmentCreate,
    InboundShipmentResponse,
    MedicalSupplyCreate,
    MedicalSupplyListResponse,
    MedicalSupplyResponse,
    MedicalSupplyUpdate,
    OutboundShipmentCreate,
    OutboundShipmentResponse,
    OrderListResponse,
)
from src.inventory.service import (
    create_inbound_shipment,
    create_medical_supply,
    create_outbound_shipment,
    get_medical_supply,
    list_medical_supplies,
    list_orders,
    seed_inventory,
    update_medical_supply,
)

router = APIRouter(prefix="/inventory", tags=["inventory"])


# ── MedicalSupply (product-equivalent) endpoints ────────────


@router.get("/products", response_model=MedicalSupplyListResponse)
def list_products(
    category: str | None = Query(None, description="Filter by category"),
    warehouse: str | None = Query(None, description="Filter by warehouse"),
    is_active: bool | None = Query(None, description="Filter by active status"),
    db: Session = Depends(get_db),
):
    """List all medical supplies with computed ``current_stock``."""
    items = list_medical_supplies(db, category=category, warehouse=warehouse, is_active=is_active)
    return MedicalSupplyListResponse(items=items, total=len(items))


@router.post(
    "/products",
    response_model=MedicalSupplyResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_product(
    data: MedicalSupplyCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Create a new medical supply item. Requires authentication."""
    return create_medical_supply(db, data)


@router.get("/products/{product_id}", response_model=MedicalSupplyResponse)
def get_product(
    product_id: int,
    db: Session = Depends(get_db),
):
    """Get a single medical supply by ID with computed stock."""
    return get_medical_supply(db, product_id)


@router.patch("/products/{product_id}", response_model=MedicalSupplyResponse)
def update_product(
    product_id: int,
    data: MedicalSupplyUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Update a medical supply item. Requires authentication."""
    return update_medical_supply(db, product_id, data)


# ── Order endpoints ─────────────────────────────────────────


@router.post(
    "/orders/inbound",
    response_model=InboundShipmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_inbound(
    data: InboundShipmentCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Record an inbound shipment (stock received). Requires authentication."""
    return create_inbound_shipment(db, data, current_user["id"])


@router.post(
    "/orders/outbound",
    response_model=OutboundShipmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_outbound(
    data: OutboundShipmentCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Record an outbound shipment (stock dispensed). Requires authentication.

    Returns 400 if insufficient stock is available.
    """
    return create_outbound_shipment(db, data, current_user["id"])


@router.get("/orders", response_model=OrderListResponse)
def list_all_orders(
    medical_supply_id: int | None = Query(None, description="Filter by supply ID"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """List order history with product details (eager-loaded)."""
    result = list_orders(db, medical_supply_id=medical_supply_id, limit=limit, offset=offset)
    return OrderListResponse(**result)


# ── Seed endpoint (convenience for setup) ───────────────────


@router.post("/seed", status_code=status.HTTP_200_OK)
def seed_database(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Seed the inventory database with sample data (only if empty).

    Requires authentication. Returns counts of seeded records.
    """
    result = seed_inventory(db, current_user["id"])
    return {
        "message": "Inventory seeded" if result["medical_supplies"] > 0 else "Inventory already contains data",
        **result,
    }
