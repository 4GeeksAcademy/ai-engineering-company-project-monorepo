from datetime import datetime

from fastapi.testclient import TestClient
import pytest

import database
from main import app
from seed import SUPPLIERS_SEED, seed_suppliers


@pytest.fixture

def client(tmp_path, monkeypatch):
    """Use a fresh temporary supplier database, including during startup."""
    db_path = tmp_path / "suppliers.json"
    monkeypatch.setattr(database, "DEFAULT_DATABASE_PATH", db_path)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture

def supplier_payload():
    return {
        "name": "Test Supplier",
        "country": "Colombia",
        "categories": ["carne"],
        "rate_per_unit": 100.0,
        "currency": "COP",
        "status": "active",
        "contact_email": "supplier@example.com",
        "notes": "Test record",
    }


def test_startup_seeds_initial_suppliers(client):
    response = client.get("/suppliers")

    assert response.status_code == 200
    assert len(response.json()) == 15


def test_create_supplier_returns_201_and_generated_fields(client, supplier_payload):
    response = client.post("/suppliers", json=supplier_payload)

    assert response.status_code == 201
    supplier = response.json()
    assert isinstance(supplier["id"], int)
    assert supplier["name"] == supplier_payload["name"]
    assert supplier["updated_at"]


def test_list_suppliers_and_filter_by_country(client):
    response = client.get("/suppliers", params={"country": "USA"})

    assert response.status_code == 200
    suppliers = response.json()
    assert len(suppliers) == 6
    assert all(supplier["country"] == "USA" for supplier in suppliers)


def test_list_suppliers_filter_by_category_membership(client):
    response = client.get("/suppliers", params={"category": "bebidas"})

    assert response.status_code == 200
    suppliers = response.json()
    assert len(suppliers) == 3
    assert all("bebidas" in supplier["categories"] for supplier in suppliers)


def test_list_suppliers_combines_filters_with_and(client):
    response = client.get(
        "/suppliers",
        params={"country": "USA", "category": "bebidas"},
    )

    assert response.status_code == 200
    suppliers = response.json()
    assert len(suppliers) == 1
    assert suppliers[0]["name"] == "Latin Flavors Inc."


def test_invalid_filter_returns_422(client):
    response = client.get("/suppliers", params={"country": "Canada"})

    assert response.status_code == 422


def test_get_supplier_returns_404_for_missing_id(client):
    response = client.get("/suppliers/9999")

    assert response.status_code == 404


def test_get_supplier_returns_supplier(client):
    supplier_id = client.get("/suppliers").json()[0]["id"]

    response = client.get(f"/suppliers/{supplier_id}")

    assert response.status_code == 200
    assert response.json()["id"] == supplier_id


def test_create_rejects_invalid_data_without_database_modification(
    client, supplier_payload
):
    initial_count = len(client.get("/suppliers").json())
    invalid_payload = {**supplier_payload, "currency": "USD"}

    response = client.post("/suppliers", json=invalid_payload)

    assert response.status_code == 422
    assert len(client.get("/suppliers").json()) == initial_count


def test_rate_update_changes_rate_and_updated_at_only(client):
    supplier = client.get("/suppliers").json()[0]
    supplier_id = supplier["id"]
    old_timestamp = supplier["updated_at"]

    response = client.patch(
        f"/suppliers/{supplier_id}/rate",
        json={"rate_per_unit": 12345.0},
    )

    assert response.status_code == 200
    updated = response.json()
    assert updated["rate_per_unit"] == 12345.0
    assert updated["updated_at"] != old_timestamp
    assert datetime.fromisoformat(updated["updated_at"])
    assert updated["updated_at"].endswith("Z") or "+00:00" in updated["updated_at"]


def test_rate_update_rejects_non_positive_values_without_modification(client):
    supplier = client.get("/suppliers").json()[0]
    old_timestamp = supplier["updated_at"]

    response = client.patch(
        f"/suppliers/{supplier['id']}/rate",
        json={"rate_per_unit": 0},
    )

    assert response.status_code == 422
    unchanged = client.get(f"/suppliers/{supplier['id']}").json()
    assert unchanged["rate_per_unit"] == supplier["rate_per_unit"]
    assert unchanged["updated_at"] == old_timestamp


def test_rate_update_returns_404_for_missing_supplier(client):
    response = client.patch("/suppliers/9999/rate", json={"rate_per_unit": 20})

    assert response.status_code == 404


def test_status_update_preserves_rate_timestamp(client):
    supplier = client.get("/suppliers").json()[0]

    response = client.patch(
        f"/suppliers/{supplier['id']}/status",
        json={"status": "suspended"},
    )

    assert response.status_code == 200
    updated = response.json()
    assert updated["status"] == "suspended"
    assert updated["updated_at"] == supplier["updated_at"]


def test_status_update_rejects_invalid_status_without_modification(client):
    supplier = client.get("/suppliers").json()[0]

    response = client.patch(
        f"/suppliers/{supplier['id']}/status",
        json={"status": "inactive"},
    )

    assert response.status_code == 422
    unchanged = client.get(f"/suppliers/{supplier['id']}").json()
    assert unchanged["status"] == supplier["status"]


def test_status_update_returns_404_for_missing_supplier(client):
    response = client.patch("/suppliers/9999/status", json={"status": "active"})

    assert response.status_code == 404


def test_delete_supplier_returns_200_confirmation(client):
    supplier_id = client.get("/suppliers").json()[0]["id"]

    response = client.delete(f"/suppliers/{supplier_id}")

    assert response.status_code == 200
    assert response.json() == {"message": "Supplier deleted successfully"}
    assert client.get(f"/suppliers/{supplier_id}").status_code == 404


def test_deleted_seed_supplier_is_not_restored_by_seeding_or_restart(client):
    seeded_supplier = next(
        supplier
        for supplier in client.get("/suppliers").json()
        if supplier["name"] == SUPPLIERS_SEED[0]["name"]
    )

    response = client.delete(f"/suppliers/{seeded_supplier['id']}")

    assert response.status_code == 200
    assert len(client.get("/suppliers").json()) == 14

    # Manual seeding and a subsequent application startup both use this path.
    assert seed_suppliers() == 0
    assert len(client.get("/suppliers").json()) == 14

    with TestClient(app) as restarted_client:
        suppliers = restarted_client.get("/suppliers").json()
        assert len(suppliers) == 14
        assert all(item["name"] != seeded_supplier["name"] for item in suppliers)


def test_delete_missing_supplier_returns_404(client):
    response = client.delete("/suppliers/9999")

    assert response.status_code == 404
