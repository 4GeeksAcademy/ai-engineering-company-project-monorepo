"""
Pydantic API schemas for the Inventory Management module.

Request and response models are kept separate from SQLModel table classes
to maintain a clean API contract. ``current_stock`` is a computed field
in responses and is never accepted as request input.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


# ── MedicalSupply (product-equivalent) ──────────────────────


class MedicalSupplyCreate(BaseModel):
    """Request body for creating a new medical supply item."""

    name: str = Field(..., min_length=1, max_length=255)
    sku: str = Field(..., min_length=1, max_length=100)
    description: str = Field(default="", max_length=1000)
    category: str = Field(default="supplies", max_length=100)
    unit: str = Field(default="unit", max_length=50)
    warehouse: str = Field(default="main", max_length=100)
    unit_price: Decimal = Field(default=Decimal("0.00"), max_digits=10, decimal_places=2)
    is_active: bool = Field(default=True)


class MedicalSupplyUpdate(BaseModel):
    """Request body for updating an existing medical supply item."""

    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    category: str | None = Field(default=None, max_length=100)
    unit: str | None = Field(default=None, max_length=50)
    warehouse: str | None = Field(default=None, max_length=100)
    unit_price: Decimal | None = Field(default=None, max_digits=10, decimal_places=2)
    is_active: bool | None = None


class MedicalSupplyResponse(BaseModel):
    """Response model for a medical supply item, including computed stock."""

    id: int
    name: str
    sku: str
    description: str
    category: str
    unit: str
    warehouse: str
    unit_price: Decimal
    is_active: bool
    current_stock: int = 0
    created_at: datetime
    updated_at: datetime


class MedicalSupplyListResponse(BaseModel):
    """Response wrapper for a list of medical supplies."""

    items: list[MedicalSupplyResponse]
    total: int


# ── InboundShipment ─────────────────────────────────────────


class InboundShipmentCreate(BaseModel):
    """Request body for recording an inbound shipment."""

    medical_supply_id: int = Field(..., gt=0)
    quantity: int = Field(..., gt=0)
    supplier_name: str = Field(default="", max_length=255)
    notes: str = Field(default="", max_length=1000)


class InboundShipmentResponse(BaseModel):
    """Response model for an inbound shipment record."""

    id: int
    medical_supply_id: int
    quantity: int
    created_at: datetime
    user_uuid: str
    supplier_name: str
    notes: str
    medical_supply_name: str = ""


# ── OutboundShipment ────────────────────────────────────────


class OutboundShipmentCreate(BaseModel):
    """Request body for recording an outbound shipment."""

    medical_supply_id: int = Field(..., gt=0)
    quantity: int = Field(..., gt=0)
    destination_clinic: str = Field(default="", max_length=255)
    notes: str = Field(default="", max_length=1000)


class OutboundShipmentResponse(BaseModel):
    """Response model for an outbound shipment record."""

    id: int
    medical_supply_id: int
    quantity: int
    created_at: datetime
    user_uuid: str
    destination_clinic: str
    notes: str
    medical_supply_name: str = ""


# ── Order list response ─────────────────────────────────────


class OrderListResponse(BaseModel):
    """Response wrapper for combined order history."""

    inbound: list[InboundShipmentResponse] = []
    outbound: list[OutboundShipmentResponse] = []
    total: int = 0
