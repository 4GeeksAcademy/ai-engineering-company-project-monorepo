from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request

from database import SupplierDirectory
from models import Category, Country, Supplier, SupplierCreate, SupplierRateUpdate, SupplierStatusUpdate


router = APIRouter(prefix="/suppliers", tags=["Suppliers"])


def get_directory(request: Request) -> SupplierDirectory:
    return request.app.state.supplier_directory


Directory = Annotated[SupplierDirectory, Depends(get_directory)]


def require_supplier(supplier: Supplier | None) -> Supplier:
    if supplier is None:
        raise HTTPException(status_code=404, detail="Supplier not found.")
    return supplier


@router.post("", status_code=201)
def create_supplier(payload: SupplierCreate, directory: Directory) -> Supplier:
    return directory.create(payload)


@router.get("")
def list_suppliers(
    directory: Directory, country: Country | None = None, category: Category | None = None
) -> list[Supplier]:
    return directory.list(country, category)


@router.get("/{id}")
def get_supplier(id: int, directory: Directory) -> Supplier:
    return require_supplier(directory.get(id))


@router.patch("/{id}/rate")
def update_supplier_rate(id: int, payload: SupplierRateUpdate, directory: Directory) -> Supplier:
    return require_supplier(directory.update(id, payload.model_dump(mode="json")))


@router.patch("/{id}/status")
def update_supplier_status(id: int, payload: SupplierStatusUpdate, directory: Directory) -> Supplier:
    return require_supplier(directory.update(id, payload.model_dump(mode="json")))


@router.delete("/{id}")
def delete_supplier(id: int, directory: Directory) -> dict[str, int]:
    if not directory.delete(id):
        raise HTTPException(status_code=404, detail="Supplier not found.")
    return {"id": id}
