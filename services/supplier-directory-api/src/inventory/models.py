"""
SQLModel ORM tables for HealthCore Inventory Management.

Entity naming follows HealthCore's domain vocabulary:
  - MedicalSupply  : the product-equivalent (items stocked and distributed)
  - InboundShipment: stock received from suppliers (inbound orders)
  - OutboundShipment: stock dispensed to clinics (outbound orders)

Stock is computed as SUM(inbound) - SUM(outbound); there is no editable
``current_stock`` column.
"""

from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Optional

from sqlmodel import Field, Relationship, SQLModel


# ── MedicalSupply (product-equivalent) ──────────────────────


class MedicalSupply(SQLModel, table=True):
    """An inventory item — e.g. gloves, syringes, PPE."""

    __tablename__ = "medical_supplies"  # type: ignore[arg-type]

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(min_length=1, max_length=255)
    sku: str = Field(min_length=1, max_length=100, unique=True, index=True)
    description: str = Field(default="", max_length=1000)
    category: str = Field(
        default="supplies",
        max_length=100,
        description="e.g. ppe, medication, diagnostic, surgical, office",
    )
    unit: str = Field(
        default="unit",
        max_length=50,
        description="Unit of measure: box, unit, pack, case, etc.",
    )
    warehouse: str = Field(
        default="main",
        max_length=100,
        description="Warehouse or scope partition for stock calculation",
    )
    unit_price: Decimal = Field(
        default=Decimal("0.00"),
        max_digits=10,
        decimal_places=2,
        description="Cost per unit in USD",
    )
    is_active: bool = Field(default=True)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    # ── Relationships ───────────────────────────────────────
    inbound_shipments: list["InboundShipment"] = Relationship(back_populates="medical_supply")
    outbound_shipments: list["OutboundShipment"] = Relationship(back_populates="medical_supply")


# ── InboundShipment ─────────────────────────────────────────


class InboundShipment(SQLModel, table=True):
    """Stock received from a supplier."""

    __tablename__ = "inbound_shipments"  # type: ignore[arg-type]

    id: Optional[int] = Field(default=None, primary_key=True)
    medical_supply_id: int = Field(
        foreign_key="medical_supplies.id", index=True, ondelete="CASCADE"
    )
    quantity: int = Field(gt=0, description="Positive quantity received")
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    user_uuid: str = Field(
        max_length=255,
        description="UUID of the authenticated TinyDB user who recorded this shipment",
    )
    supplier_name: str = Field(default="", max_length=255)
    notes: str = Field(default="", max_length=1000)

    # ── Relationships ───────────────────────────────────────
    medical_supply: MedicalSupply = Relationship(back_populates="inbound_shipments")


# ── OutboundShipment ────────────────────────────────────────


class OutboundShipment(SQLModel, table=True):
    """Stock dispensed to a clinic (outbound order)."""

    __tablename__ = "outbound_shipments"  # type: ignore[arg-type]

    id: Optional[int] = Field(default=None, primary_key=True)
    medical_supply_id: int = Field(
        foreign_key="medical_supplies.id", index=True, ondelete="CASCADE"
    )
    quantity: int = Field(gt=0, description="Positive quantity dispensed")
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    user_uuid: str = Field(
        max_length=255,
        description="UUID of the authenticated TinyDB user who recorded this shipment",
    )
    destination_clinic: str = Field(default="", max_length=255)
    notes: str = Field(default="", max_length=1000)

    # ── Relationships ───────────────────────────────────────
    medical_supply: MedicalSupply = Relationship(back_populates="outbound_shipments")
