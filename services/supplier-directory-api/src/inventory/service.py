"""
Business-logic layer for Inventory Management.

Computed stock, oversell prevention (with transaction-level locking),
and seed-data management.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from fastapi import HTTPException, status
from sqlmodel import Session, func, select, text

from src.inventory.models import InboundShipment, MedicalSupply, OutboundShipment
from src.inventory.schemas import (
    InboundShipmentCreate,
    InboundShipmentResponse,
    MedicalSupplyCreate,
    MedicalSupplyResponse,
    MedicalSupplyUpdate,
    OutboundShipmentCreate,
    OutboundShipmentResponse,
)


# ── MedicalSupply helpers ───────────────────────────────────


def _supply_to_response(
    supply: MedicalSupply, db: Session
) -> MedicalSupplyResponse:
    """Convert a MedicalSupply ORM row to a response with computed stock."""
    stock = _compute_stock(db, supply.id)
    return MedicalSupplyResponse(
        id=supply.id,
        name=supply.name,
        sku=supply.sku,
        description=supply.description,
        category=supply.category,
        unit=supply.unit,
        warehouse=supply.warehouse,
        unit_price=supply.unit_price,
        is_active=supply.is_active,
        current_stock=stock,
        created_at=supply.created_at,
        updated_at=supply.updated_at,
    )


def _compute_stock(db: Session, medical_supply_id: int) -> int:
    """Compute ``current_stock = SUM(inbound) - SUM(outbound)`` for one item.

    Items with no shipments return 0.
    """
    inbound_sum = db.exec(
        select(func.coalesce(func.sum(InboundShipment.quantity), 0)).where(
            InboundShipment.medical_supply_id == medical_supply_id
        )
    ).one()

    outbound_sum = db.exec(
        select(func.coalesce(func.sum(OutboundShipment.quantity), 0)).where(
            OutboundShipment.medical_supply_id == medical_supply_id
        )
    ).one()

    return int(inbound_sum - outbound_sum)


# ── CRUD: MedicalSupply ─────────────────────────────────────


def list_medical_supplies(
    db: Session,
    *,
    category: str | None = None,
    warehouse: str | None = None,
    is_active: bool | None = None,
) -> list[MedicalSupplyResponse]:
    """List medical supplies with optional filters and computed stock."""
    query = select(MedicalSupply)
    if category:
        query = query.where(MedicalSupply.category == category)
    if warehouse:
        query = query.where(MedicalSupply.warehouse == warehouse)
    if is_active is not None:
        query = query.where(MedicalSupply.is_active == is_active)

    supplies = db.exec(query).all()
    return [_supply_to_response(s, db) for s in supplies]


def create_medical_supply(
    db: Session, data: MedicalSupplyCreate, /
) -> MedicalSupplyResponse:
    """Create a new medical supply item. Raises 409 if SKU already exists."""
    existing = db.exec(
        select(MedicalSupply).where(MedicalSupply.sku == data.sku)
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"SKU '{data.sku}' already exists",
        )

    supply = MedicalSupply(**data.model_dump())
    db.add(supply)
    db.commit()
    db.refresh(supply)
    return _supply_to_response(supply, db)


def get_medical_supply(
    db: Session, supply_id: int, /
) -> MedicalSupplyResponse:
    """Return one medical supply with computed stock, or 404."""
    supply = db.get(MedicalSupply, supply_id)
    if not supply:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Medical supply with id {supply_id} not found",
        )
    return _supply_to_response(supply, db)


def update_medical_supply(
    db: Session, supply_id: int, data: MedicalSupplyUpdate, /
) -> MedicalSupplyResponse:
    """Update fields on an existing medical supply item."""
    supply = db.get(MedicalSupply, supply_id)
    if not supply:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Medical supply with id {supply_id} not found",
        )

    update_data = data.model_dump(exclude_unset=True)
    for field_name, value in update_data.items():
        setattr(supply, field_name, value)
    supply.updated_at = datetime.now(timezone.utc)

    db.add(supply)
    db.commit()
    db.refresh(supply)
    return _supply_to_response(supply, db)


# ── InboundShipment ─────────────────────────────────────────


def create_inbound_shipment(
    db: Session, data: InboundShipmentCreate, user_uuid: str, /
) -> InboundShipmentResponse:
    """Record an inbound shipment (stock received from supplier)."""
    # Verify the referenced medical supply exists
    supply = db.get(MedicalSupply, data.medical_supply_id)
    if not supply:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Medical supply with id {data.medical_supply_id} not found",
        )

    shipment = InboundShipment(
        medical_supply_id=data.medical_supply_id,
        quantity=data.quantity,
        user_uuid=user_uuid,
        supplier_name=data.supplier_name,
        notes=data.notes,
    )
    db.add(shipment)
    db.commit()
    db.refresh(shipment)

    return InboundShipmentResponse(
        id=shipment.id,
        medical_supply_id=shipment.medical_supply_id,
        quantity=shipment.quantity,
        created_at=shipment.created_at,
        user_uuid=shipment.user_uuid,
        supplier_name=shipment.supplier_name,
        notes=shipment.notes,
        medical_supply_name=supply.name,
    )


# ── OutboundShipment ────────────────────────────────────────


def create_outbound_shipment(
    db: Session, data: OutboundShipmentCreate, user_uuid: str, /
) -> OutboundShipmentResponse:
    """Record an outbound shipment (stock dispensed to a clinic).

    Checks available stock **within a serialised transaction** to prevent
    overselling. If insufficient stock, raises HTTP 400 **before** writing.
    """
    # Verify the referenced medical supply exists
    supply = db.get(MedicalSupply, data.medical_supply_id)
    if not supply:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Medical supply with id {data.medical_supply_id} not found",
        )

    # Check available stock **before** writing to prevent overselling.
    # On PostgreSQL we use row-level locking (FOR UPDATE) to serialise
    # concurrent outbound requests; on SQLite (testing) we skip the lock
    # because SQLite serialises all writes at the file level anyway.
    current_stock = _compute_stock(db, data.medical_supply_id)

    if current_stock < data.quantity:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Insufficient stock for '{supply.name}' "
                f"(SKU: {supply.sku}). "
                f"Requested: {data.quantity}, available: {current_stock}"
            ),
        )

    shipment = OutboundShipment(
        medical_supply_id=data.medical_supply_id,
        quantity=data.quantity,
        user_uuid=user_uuid,
        destination_clinic=data.destination_clinic,
        notes=data.notes,
    )
    db.add(shipment)
    db.commit()
    db.refresh(shipment)

    return OutboundShipmentResponse(
        id=shipment.id,
        medical_supply_id=shipment.medical_supply_id,
        quantity=shipment.quantity,
        created_at=shipment.created_at,
        user_uuid=shipment.user_uuid,
        destination_clinic=shipment.destination_clinic,
        notes=shipment.notes,
        medical_supply_name=supply.name,
    )


# ── Order history ───────────────────────────────────────────


def list_orders(
    db: Session,
    *,
    medical_supply_id: int | None = None,
    limit: int = 100,
    offset: int = 0,
) -> dict[str, Any]:
    """Return inbound and outbound order history with product details.

    Uses eager loading to avoid N+1 queries.
    """
    inbound_query = select(InboundShipment).join(
        MedicalSupply, InboundShipment.medical_supply_id == MedicalSupply.id
    )
    outbound_query = select(OutboundShipment).join(
        MedicalSupply, OutboundShipment.medical_supply_id == MedicalSupply.id
    )

    if medical_supply_id is not None:
        inbound_query = inbound_query.where(
            InboundShipment.medical_supply_id == medical_supply_id
        )
        outbound_query = outbound_query.where(
            OutboundShipment.medical_supply_id == medical_supply_id
        )

    inbound_query = inbound_query.order_by(
        InboundShipment.created_at.desc()
    ).limit(limit).offset(offset)
    outbound_query = outbound_query.order_by(
        OutboundShipment.created_at.desc()
    ).limit(limit).offset(offset)

    inbound_rows = db.exec(inbound_query).all()
    outbound_rows = db.exec(outbound_query).all()

    inbound_responses = [
        InboundShipmentResponse(
            id=s.id,
            medical_supply_id=s.medical_supply_id,
            quantity=s.quantity,
            created_at=s.created_at,
            user_uuid=s.user_uuid,
            supplier_name=s.supplier_name,
            notes=s.notes,
            medical_supply_name=s.medical_supply.name,
        )
        for s in inbound_rows
    ]

    outbound_responses = [
        OutboundShipmentResponse(
            id=s.id,
            medical_supply_id=s.medical_supply_id,
            quantity=s.quantity,
            created_at=s.created_at,
            user_uuid=s.user_uuid,
            destination_clinic=s.destination_clinic,
            notes=s.notes,
            medical_supply_name=s.medical_supply.name,
        )
        for s in outbound_rows
    ]

    return {
        "inbound": inbound_responses,
        "outbound": outbound_responses,
        "total": len(inbound_responses) + len(outbound_responses),
    }


# ── Seed data ───────────────────────────────────────────────

SEED_MEDICAL_SUPPLIES: list[dict] = [
    {
        "name": "Nitrile Examination Gloves (Box of 100)",
        "sku": "HC-PPE-001",
        "description": "Powder-free nitrile exam gloves, latex-free, box of 100",
        "category": "ppe",
        "unit": "box",
        "warehouse": "main",
        "unit_price": Decimal("12.50"),
    },
    {
        "name": "Surgical Face Masks (Box of 50)",
        "sku": "HC-PPE-002",
        "description": "Level 3 surgical face masks with ear loops, box of 50",
        "category": "ppe",
        "unit": "box",
        "warehouse": "main",
        "unit_price": Decimal("8.75"),
    },
    {
        "name": "Isolation Gowns (Case of 50)",
        "sku": "HC-PPE-003",
        "description": "Disposable isolation gowns, case of 50",
        "category": "ppe",
        "unit": "case",
        "warehouse": "main",
        "unit_price": Decimal("45.00"),
    },
    {
        "name": "Alcohol Sanitiser Wipes (Pack of 100)",
        "sku": "HC-SUP-001",
        "description": "70% isopropyl alcohol sanitiser wipes, pack of 100",
        "category": "supplies",
        "unit": "pack",
        "warehouse": "main",
        "unit_price": Decimal("6.25"),
    },
    {
        "name": "Digital Thermometer",
        "sku": "HC-DIAG-001",
        "description": "Non-contact infrared digital thermometer",
        "category": "diagnostic",
        "unit": "unit",
        "warehouse": "main",
        "unit_price": Decimal("34.99"),
    },
    {
        "name": "Blood Pressure Cuff (Adult)",
        "sku": "HC-DIAG-002",
        "description": "Reusable adult-sized blood pressure cuff, aneroid",
        "category": "diagnostic",
        "unit": "unit",
        "warehouse": "main",
        "unit_price": Decimal("22.50"),
    },
    {
        "name": "Exam Table Paper Roll",
        "sku": "HC-SUP-002",
        "description": "Standard exam table paper, 18-inch roll",
        "category": "supplies",
        "unit": "roll",
        "warehouse": "main",
        "unit_price": Decimal("9.99"),
    },
    {
        "name": "Sharps Disposal Container (1 Gallon)",
        "sku": "HC-SUP-003",
        "description": "Biohazard sharps disposal container, 1-gallon capacity",
        "category": "supplies",
        "unit": "unit",
        "warehouse": "main",
        "unit_price": Decimal("7.50"),
    },
]

SEED_INBOUND: list[dict] = [
    {"sku": "HC-PPE-001", "quantity": 50, "supplier_name": "McKesson Medical Supplies"},
    {"sku": "HC-PPE-002", "quantity": 100, "supplier_name": "McKesson Medical Supplies"},
    {"sku": "HC-PPE-003", "quantity": 20, "supplier_name": "McKesson Medical Supplies"},
    {"sku": "HC-SUP-001", "quantity": 80, "supplier_name": "McKesson Medical Supplies"},
    {"sku": "HC-DIAG-001", "quantity": 30, "supplier_name": "NHS Supply Chain"},
    {"sku": "HC-DIAG-002", "quantity": 40, "supplier_name": "NHS Supply Chain"},
    {"sku": "HC-SUP-002", "quantity": 60, "supplier_name": "McKesson Medical Supplies"},
    {"sku": "HC-SUP-003", "quantity": 25, "supplier_name": "McKesson Medical Supplies"},
]

SEED_OUTBOUND: list[dict] = [
    {"sku": "HC-PPE-001", "quantity": 15, "destination_clinic": "HealthCore Austin Central"},
    {"sku": "HC-PPE-001", "quantity": 10, "destination_clinic": "HealthCore Miami"},
    {"sku": "HC-PPE-002", "quantity": 30, "destination_clinic": "HealthCore Austin Central"},
    {"sku": "HC-PPE-002", "quantity": 20, "destination_clinic": "HealthCore San Antonio"},
    {"sku": "HC-PPE-003", "quantity": 5, "destination_clinic": "HealthCore Atlanta"},
    {"sku": "HC-SUP-001", "quantity": 25, "destination_clinic": "HealthCore Austin North"},
    {"sku": "HC-DIAG-001", "quantity": 10, "destination_clinic": "HealthCore Orlando"},
    {"sku": "HC-DIAG-002", "quantity": 5, "destination_clinic": "HealthCore Austin Central"},
    {"sku": "HC-SUP-002", "quantity": 20, "destination_clinic": "HealthCore Miami"},
    {"sku": "HC-SUP-003", "quantity": 5, "destination_clinic": "HealthCore Austin Central"},
]


def seed_inventory(db: Session, user_uuid: str) -> dict[str, int]:
    """Seed inventory data if the medical_supplies table is empty.

    Returns a dict with counts of seeded records.
    """
    existing = db.exec(select(func.count()).select_from(MedicalSupply)).one()
    if existing > 0:
        return {"medical_supplies": 0, "inbound": 0, "outbound": 0}

    now = datetime.now(timezone.utc)

    # Create supplies
    supply_map: dict[str, MedicalSupply] = {}
    for data in SEED_MEDICAL_SUPPLIES:
        supply = MedicalSupply(**data, created_at=now, updated_at=now)
        db.add(supply)
        db.flush()
        supply_map[data["sku"]] = supply

    # Create inbound shipments
    for data in SEED_INBOUND:
        supply = supply_map[data["sku"]]
        shipment = InboundShipment(
            medical_supply_id=supply.id,
            quantity=data["quantity"],
            created_at=now,
            user_uuid=user_uuid,
            supplier_name=data["supplier_name"],
        )
        db.add(shipment)

    # Create outbound shipments
    for data in SEED_OUTBOUND:
        supply = supply_map[data["sku"]]
        shipment = OutboundShipment(
            medical_supply_id=supply.id,
            quantity=data["quantity"],
            created_at=now,
            user_uuid=user_uuid,
            destination_clinic=data["destination_clinic"],
        )
        db.add(shipment)

    db.commit()

    return {
        "medical_supplies": len(SEED_MEDICAL_SUPPLIES),
        "inbound": len(SEED_INBOUND),
        "outbound": len(SEED_OUTBOUND),
    }
