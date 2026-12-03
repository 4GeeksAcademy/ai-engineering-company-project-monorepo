import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from database import SupplierDirectory
from main import create_app
from models import SupplierCreate
from seed_data import SUPPLIERS_SEED


TEST_SUPPLIER = {
    "name": "QA Parcel Service",
    "country": "USA",
    "categories": ["carrier_last_mile", "carrier_international"],
    "rate_per_shipment": 9.25,
    "currency": "USD",
    "status": "active",
    "service_zone": "Test region",
    "contact_email": "ops@example.invalid",
    "notes": "Synthetic supplier for API verification.",
}


class SupplierDirectoryTests(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.path = Path(temp) / "isolated" / "suppliers.json"
        self.app = create_app(self.path)

    def test_startup_loads_exact_briefing_data(self):
        with TestClient(self.app) as client:
            response = client.get("/suppliers")
        self.assertEqual(response.status_code, 200)
        suppliers = response.json()
        self.assertEqual(len(suppliers), 15)
        self.assertEqual(len({record["id"] for record in suppliers}), 15)
        for actual, original in zip(suppliers, SUPPLIERS_SEED, strict=True):
            self.assertIsInstance(actual.pop("id"), int)
            self.assertEqual(datetime.fromisoformat(actual.pop("updated_at")).tzinfo, timezone.utc)
            self.assertEqual(actual, SupplierCreate.model_validate(original).model_dump(mode="json"))

    def test_seed_script_routine_is_idempotent(self):
        with SupplierDirectory(self.path) as directory:
            self.assertEqual(directory.seed(), 15)
        with SupplierDirectory(self.path) as directory:
            self.assertEqual(directory.seed(), 0)
            self.assertEqual(len(directory.list(None, None)), 15)

    def test_country_category_and_intersecting_filters(self):
        cases = [
            ({"country": "USA"}, 9),
            ({"country": "Spain"}, 6),
            ({"category": "carrier_international"}, 2),
            ({"country": "Spain", "category": "carrier_last_mile"}, 4),
            ({"country": "Spain", "category": "fleet_maintenance"}, 0),
        ]
        with TestClient(self.app) as client:
            for params, count in cases:
                with self.subTest(params=params):
                    response = client.get("/suppliers", params=params)
                    self.assertEqual(response.status_code, 200)
                    records = response.json()
                    self.assertEqual(len(records), count)
                    for row in records:
                        if "country" in params:
                            self.assertEqual(row["country"], params["country"])
                        if "category" in params:
                            self.assertIn(params["category"], row["categories"])
            self.assertEqual(client.get("/suppliers?category=invalid").status_code, 422)

    def test_create_get_update_and_restart(self):
        with TestClient(self.app) as client:
            result = client.post("/suppliers", json=TEST_SUPPLIER)
            self.assertEqual(result.status_code, 201)
            supplier = result.json()
            supplier_path = f"/suppliers/{supplier['id']}"
            self.assertEqual(client.get(supplier_path).json(), supplier)

            response = client.patch(supplier_path + "/rate", json={"rate_per_shipment": 10})
            self.assertEqual(response.status_code, 200)
            updated_rate = response.json()
            self.assertEqual(updated_rate["rate_per_shipment"], 10)
            self.assertGreater(
                datetime.fromisoformat(updated_rate["updated_at"]),
                datetime.fromisoformat(supplier["updated_at"]),
            )

            response = client.patch(supplier_path + "/status", json={"status": "suspended"})
            self.assertEqual(response.status_code, 200)
            suspended = response.json()
            self.assertEqual(suspended["status"], "suspended")
            self.assertEqual(suspended["updated_at"], updated_rate["updated_at"])

        with TestClient(create_app(self.path)) as client:
            self.assertEqual(client.get(supplier_path).json(), suspended)
            response = client.patch(supplier_path + "/status", json={"status": "active"})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["status"], "active")
            self.assertEqual(client.delete(supplier_path).json(), {"id": supplier["id"]})
        with TestClient(create_app(self.path)) as client:
            self.assertEqual(client.get(supplier_path).status_code, 404)
            self.assertEqual(len(client.get("/suppliers").json()), 15)

    def test_deleted_seed_stays_deleted_in_disposable_database(self):
        self.enterContext(patch("database.SUPPLIERS_SEED", [TEST_SUPPLIER]))
        with TestClient(self.app) as client:
            supplier_id = client.get("/suppliers").json()[0]["id"]
            self.assertEqual(client.delete(f"/suppliers/{supplier_id}").status_code, 200)
        with SupplierDirectory(self.path) as directory:
            self.assertEqual(directory.seed(), 0)
        with TestClient(create_app(self.path)) as client:
            self.assertEqual(client.get(f"/suppliers/{supplier_id}").status_code, 404)
            self.assertEqual(client.get("/suppliers").json(), [])

    def test_validation_failures_leave_storage_unchanged(self):
        invalid_fields = [
            {"name": "  "}, {"country": "Canada"}, {"country": "Spain"},
            {"currency": "CAD"}, {"categories": []}, {"categories": ["invalid"]},
            {"status": "paused"}, {"updated_at": "2026-01-01T00:00:00Z"},
            {"id": 1}, {"rate_per_shipment": True}, {"rate_per_shipment": 0},
            {"rate_per_shipment": -1}, {"rate_per_shipment": "9.25"},
        ]
        with TestClient(self.app) as client:
            before = self.path.read_bytes()
            for fields in invalid_fields:
                with self.subTest(fields=fields):
                    self.assertEqual(client.post("/suppliers", json=TEST_SUPPLIER | fields).status_code, 422)
            missing_country = {key: value for key, value in TEST_SUPPLIER.items() if key != "country"}
            self.assertEqual(client.post("/suppliers", json=missing_country).status_code, 422)
            self.assertEqual(client.patch("/suppliers/1/status", json={"status": "paused"}).status_code, 422)
            self.assertEqual(client.patch("/suppliers/1/rate", json={"rate_per_shipment": 0}).status_code, 422)
            self.assertEqual(
                client.patch(
                    "/suppliers/1/rate",
                    content='{"rate_per_shipment":1e999}',
                    headers={"Content-Type": "application/json"},
                ).status_code,
                422,
            )
            self.assertEqual(self.path.read_bytes(), before)

    def test_missing_supplier_operations_return_404(self):
        with TestClient(self.app) as client:
            self.assertEqual(client.get("/suppliers/999").status_code, 404)
            self.assertEqual(client.patch("/suppliers/999/rate", json={"rate_per_shipment": 1}).status_code, 404)
            self.assertEqual(client.patch("/suppliers/999/status", json={"status": "active"}).status_code, 404)
            self.assertEqual(client.delete("/suppliers/999").status_code, 404)


if __name__ == "__main__":
    unittest.main()
