"""HTTP endpoints for the supplier directory."""

from datetime import datetime, timezone
from enum import Enum

from fastapi import APIRouter, HTTPException, Query, status

from database import (
    delete_supplier,
    get_all_suppliers,
    get_supplier_by_id,
    insert_supplier,
    remember_deleted_seed_supplier,
    update_supplier,
)
from models import (
    SupplierCategory,
    SupplierCountry,
    SupplierCreate,
    SupplierRateUpdate,
    SupplierResponse,
    SupplierStatusUpdate,
)
from seed import SUPPLIERS_SEED

router = APIRouter(prefix="/suppliers", tags=["suppliers"])


def _response_model(supplier: dict) -> SupplierResponse:
    """Validate and convert a stored supplier into its API response model."""
    return SupplierResponse.model_validate(supplier)


def _enum_value(value: Enum) -> str:
    """Return a string value for enum query filters."""
    return str(value.value)


@router.post("", response_model=SupplierResponse, status_code=status.HTTP_201_CREATED)
def create_supplier(supplier_data: SupplierCreate) -> SupplierResponse:
    """Validate and save a supplier, assigning its ID and update timestamp."""
    supplier = supplier_data.model_dump(mode="python")
    supplier["updated_at"] = datetime.now(timezone.utc)
    supplier_id = insert_supplier(supplier)
    stored_supplier = get_supplier_by_id(supplier_id)
    return _response_model(stored_supplier)


@router.get("", response_model=list[SupplierResponse])
def list_suppliers(
    country: SupplierCountry | None = Query(default=None),
    category: SupplierCategory | None = Query(default=None),
) -> list[SupplierResponse]:
    """List suppliers with optional country and category filters."""
    suppliers = get_all_suppliers()
    if country is not None:
        country_value = _enum_value(country)
        suppliers = [supplier for supplier in suppliers if supplier["country"] == country_value]
    if category is not None:
        category_value = _enum_value(category)
        suppliers = [
            supplier
            for supplier in suppliers
            if category_value in supplier["categories"]
        ]
    return [_response_model(supplier) for supplier in suppliers]


@router.get("/{supplier_id}", response_model=SupplierResponse)
def read_supplier(supplier_id: int) -> SupplierResponse:
    """Retrieve one supplier by its TinyDB ID."""
    supplier = get_supplier_by_id(supplier_id)
    if supplier is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Supplier not found",
        )
    return _response_model(supplier)


@router.patch("/{supplier_id}/rate", response_model=SupplierResponse)
def update_supplier_rate(
    supplier_id: int,
    rate_update: SupplierRateUpdate,
) -> SupplierResponse:
    """Update a supplier's rate and its audit timestamp."""
    supplier = get_supplier_by_id(supplier_id)
    if supplier is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Supplier not found",
        )

    update_supplier(
        supplier_id,
        {
            "rate_per_unit": rate_update.rate_per_unit,
            "updated_at": datetime.now(timezone.utc),
        },
    )
    updated_supplier = get_supplier_by_id(supplier_id)
    return _response_model(updated_supplier)


@router.patch("/{supplier_id}/status", response_model=SupplierResponse)
def update_supplier_status(
    supplier_id: int,
    status_update: SupplierStatusUpdate,
) -> SupplierResponse:
    """Change a supplier's status without changing its rate timestamp."""
    supplier = get_supplier_by_id(supplier_id)
    if supplier is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Supplier not found",
        )

    update_supplier(supplier_id, {"status": status_update.status})
    updated_supplier = get_supplier_by_id(supplier_id)
    return _response_model(updated_supplier)


@router.delete("/{supplier_id}")
def remove_supplier(supplier_id: int) -> dict[str, str]:
    """Delete an erroneous supplier record."""
    supplier = get_supplier_by_id(supplier_id)
    if supplier is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Supplier not found",
        )

    supplier = get_supplier_by_id(supplier_id)
    seed_identity = next(
        (
            seeded
            for seeded in SUPPLIERS_SEED
            if seeded["name"] == supplier["name"]
            and seeded["country"] == supplier["country"]
        ),
        None,
    )
    deleted = delete_supplier(supplier_id)
    if deleted and seed_identity is not None:
        remember_deleted_seed_supplier(supplier["name"], supplier["country"])
    return {"message": "Supplier deleted successfully"}
