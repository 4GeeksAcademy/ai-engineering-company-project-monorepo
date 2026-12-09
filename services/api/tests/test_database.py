from datetime import datetime

from database import (
    delete_supplier,
    get_all_suppliers,
    get_supplier_by_id,
    insert_supplier,
    supplier_exists,
    update_supplier,
)
from models import SupplierCategory, SupplierCountry, SupplierCurrency, SupplierStatus


SUPPLIER = {
    "name": "Carnes del Valle S.A.S.",
    "country": "Colombia",
    "categories": ["carne"],
    "rate_per_unit": 28500.0,
    "currency": "COP",
    "status": "active",
    "contact_email": "ventas@example.com",
    "notes": "Primary supplier",
    "updated_at": "2026-12-09T12:00:00",
}


def test_insert_and_retrieve_supplier(tmp_path):
    db_path = tmp_path / "nested" / "suppliers.json"

    supplier_id = insert_supplier(SUPPLIER, db_path)

    assert isinstance(supplier_id, int)
    assert get_supplier_by_id(supplier_id, db_path) == {
        **SUPPLIER,
        "id": supplier_id,
    }
    assert get_all_suppliers(db_path) == [{**SUPPLIER, "id": supplier_id}]
    assert db_path.exists()


def test_update_supplier_fields(tmp_path):
    db_path = tmp_path / "suppliers.json"
    supplier_id = insert_supplier(SUPPLIER, db_path)

    updated = update_supplier(
        supplier_id,
        {
            "rate_per_unit": 30000.0,
            "updated_at": datetime(2026, 12, 9, 13, 30),
        },
        db_path,
    )

    assert updated is True
    assert get_supplier_by_id(supplier_id, db_path) == {
        **SUPPLIER,
        "rate_per_unit": 30000.0,
        "updated_at": "2026-12-09T13:30:00",
        "id": supplier_id,
    }


def test_delete_supplier(tmp_path):
    db_path = tmp_path / "suppliers.json"
    supplier_id = insert_supplier(SUPPLIER, db_path)

    assert delete_supplier(supplier_id, db_path) is True
    assert get_supplier_by_id(supplier_id, db_path) is None
    assert get_all_suppliers(db_path) == []


def test_missing_supplier_ids_return_empty_results(tmp_path):
    db_path = tmp_path / "suppliers.json"

    assert get_supplier_by_id(999, db_path) is None
    assert update_supplier(999, {"status": "suspended"}, db_path) is False
    assert delete_supplier(999, db_path) is False


def test_supplier_exists_matches_name_and_country(tmp_path):
    db_path = tmp_path / "suppliers.json"
    insert_supplier(SUPPLIER, db_path)

    assert supplier_exists("Carnes del Valle S.A.S.", "Colombia", db_path)
    assert not supplier_exists("Carnes del Valle S.A.S.", "USA", db_path)
    assert not supplier_exists("Another supplier", "Colombia", db_path)


def test_enum_and_datetime_values_are_serialized_for_json(tmp_path):
    db_path = tmp_path / "suppliers.json"
    supplier_data = {
        **SUPPLIER,
        "country": SupplierCountry.COLOMBIA,
        "categories": [SupplierCategory.CARNE],
        "currency": SupplierCurrency.COP,
        "status": SupplierStatus.ACTIVE,
        "updated_at": datetime(2026, 12, 9, 12, 0),
    }

    supplier_id = insert_supplier(supplier_data, db_path)
    stored_supplier = get_supplier_by_id(supplier_id, db_path)

    assert stored_supplier == {
        **SUPPLIER,
        "id": supplier_id,
    }


def test_supplier_persists_after_database_is_reopened(tmp_path):
    db_path = tmp_path / "suppliers.json"
    supplier_id = insert_supplier(SUPPLIER, db_path)

    # Each helper opens and closes TinyDB, so this lookup reads the persisted file.
    reopened_supplier = get_supplier_by_id(supplier_id, db_path)

    assert reopened_supplier == {**SUPPLIER, "id": supplier_id}
