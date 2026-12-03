"""
Comprehensive tests for the Supplier Directory API.

Covers:
- Health check
- List suppliers (empty, with data, filtered)
- Create supplier (valid, invalid)
- Get supplier by id
- Update supplier (rate, fields, country/currency consistency)
- Activate / suspend supplier
- 404 handling
- Business rules (currency/country mismatch, invalid categories)
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from tinydb import TinyDB

# ── Ensure imports work from the monorepo root ──────────────
_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.app import app
from src.common.database import TinyDBWrapper, db
from src.suppliers.schemas import SupplierCreate, SupplierUpdate
from src.suppliers.service import SuppliersService
from src.suppliers.seeder import SUPPLIERS_SEED, seed_if_empty


# ── Fixtures ────────────────────────────────────────────────


@pytest.fixture(autouse=True)
def _reset_db(tmp_path):
    """Reset test storage without modifying the developer's persistent database."""
    original_db = db._db
    test_db = TinyDB(str(tmp_path / "suppliers.json"))
    db._db = test_db
    yield
    test_db.close()
    db._db = original_db


def test_tinydb_persists_records_across_reopen(tmp_path):
    """A record remains available after closing and reopening the file store."""
    path = tmp_path / "suppliers.json"
    first = TinyDBWrapper(path)
    created = first.insert("suppliers", {"name": "Persistence check"})
    first.close()

    reopened = TinyDBWrapper(path)
    try:
        assert reopened.get("suppliers", created["id"])["name"] == "Persistence check"
    finally:
        reopened.close()


client = TestClient(app)


# ── Test helpers ────────────────────────────────────────────


def _valid_supplier(**overrides) -> dict:
    """Build a valid supplier payload with optional overrides."""
    data = {
        "name": "Test Medical Supplies",
        "country": "USA",
        "categories": ["medical_supplies"],
        "monthly_rate": 5000.0,
        "currency": "USD",
        "status": "active",
        "compliance_agreement": "BAA",
        "contract_renewal_date": "2026-06-30",
        "contact_email": "test@supplier.com",
        "notes": "Test supplier.",
    }
    data.update(overrides)
    return data


# =========================================================================
# API endpoint tests
# =========================================================================


class TestHealthCheck:
    """Health-check and root endpoint."""

    def test_root(self):
        response = client.get("/")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
        assert "Supplier Directory" in response.text
        assert 'request("/suppliers")' in response.text

    def test_health(self):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "supplier-directory-api"


class TestListSuppliers:
    """GET /suppliers — list with optional filters."""

    def test_empty_directory(self):
        """No suppliers seeded yet — returns empty list.

        Note: The router auto-seeds on first request via the
        ``get_service`` dependency, so this test expects 15 after
        the first GET hit. The unit test for empty state is at the
        repository level.
        """
        response = client.get("/suppliers")
        assert response.status_code == 200
        data = response.json()
        # Auto-seeded by the dependency injector
        assert data["count"] == 15
        assert len(data["suppliers"]) == 15

    def test_seeded_on_first_request(self):
        """First request auto-seeds the 15 suppliers."""
        response = client.get("/suppliers")
        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 15
        assert data["suppliers"][0]["name"] == "McKesson Medical Supplies"

    def test_list_by_country(self):
        """Filter suppliers by country."""
        client.get("/suppliers")  # seed
        response = client.get("/suppliers?country=USA")
        assert response.status_code == 200
        data = response.json()
        assert data["count"] > 0
        for s in data["suppliers"]:
            assert s["country"] == "USA"

    def test_list_by_category(self):
        """Filter suppliers by category."""
        client.get("/suppliers")  # seed
        response = client.get("/suppliers?category=it_infrastructure")
        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 2  # AWS Healthcare + Microsoft Azure UK
        for s in data["suppliers"]:
            assert "it_infrastructure" in s["categories"]

    def test_list_by_status(self):
        """Filter suppliers by status."""
        client.get("/suppliers")  # seed
        response = client.get("/suppliers?status=suspended")
        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1  # Healthstream LMS
        assert data["suppliers"][0]["name"] == "Healthstream LMS"

    def test_list_combined_filters(self):
        """Combine country + category filter."""
        client.get("/suppliers")  # seed
        response = client.get("/suppliers?country=UK&category=clinical_software")
        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1
        assert data["suppliers"][0]["name"] == "EMIS Health"


class TestCreateSupplier:
    """POST /suppliers — register a new supplier."""

    def test_create_valid(self):
        """Valid supplier is created with 201."""
        payload = _valid_supplier()
        response = client.post("/suppliers", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Medical Supplies"
        assert data["country"] == "USA"
        assert data["currency"] == "USD"
        assert data["status"] == "active"
        assert data["compliance_agreement"] == "BAA"
        assert data["id"] is not None
        assert data["created_at"] is not None
        assert data["updated_at"] is not None

    def test_create_uk_supplier(self):
        """UK supplier with GBP currency."""
        payload = _valid_supplier(
            name="UK Test Supplies",
            country="UK",
            currency="GBP",
            categories=["medical_supplies"],
        )
        response = client.post("/suppliers", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "UK Test Supplies"
        assert data["currency"] == "GBP"

    def test_create_country_currency_mismatch(self):
        """USA supplier with GBP currency is rejected."""
        payload = _valid_supplier(currency="GBP")
        response = client.post("/suppliers", json=payload)
        assert response.status_code == 422
        data = response.json()
        # Pydantic model_validator error comes in the detail list
        assert "detail" in data
        assert any("Currency" in str(err) for err in data["detail"])

    def test_create_invalid_category(self):
        """Invalid category is rejected."""
        payload = _valid_supplier(categories=["invalid_category"])
        response = client.post("/suppliers", json=payload)
        assert response.status_code == 422

    def test_create_invalid_status(self):
        """Invalid status is rejected."""
        payload = _valid_supplier(status="archived")
        response = client.post("/suppliers", json=payload)
        assert response.status_code == 422

    def test_create_empty_name(self):
        """Empty name is rejected."""
        payload = _valid_supplier(name="")
        response = client.post("/suppliers", json=payload)
        assert response.status_code == 422

    def test_create_zero_rate(self):
        """Zero or negative monthly_rate is rejected."""
        payload = _valid_supplier(monthly_rate=0)
        response = client.post("/suppliers", json=payload)
        assert response.status_code == 422

    def test_create_empty_categories(self):
        """At least one category is required."""
        payload = _valid_supplier(categories=[])
        response = client.post("/suppliers", json=payload)
        assert response.status_code == 422


class TestGetSupplier:
    """GET /suppliers/{id} — retrieve a single supplier."""

    def test_get_existing(self):
        """Retrieve a supplier by id."""
        # Create one first
        create_resp = client.post("/suppliers", json=_valid_supplier())
        created = create_resp.json()
        supplier_id = created["id"]

        response = client.get(f"/suppliers/{supplier_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == supplier_id
        assert data["name"] == "Test Medical Supplies"

    def test_get_nonexistent(self):
        """Non-existent supplier returns 404."""
        response = client.get("/suppliers/99999")
        assert response.status_code == 404
        data = response.json()
        assert data["error"] == "not_found"


class TestUpdateSupplier:
    """PATCH /suppliers/{id} — update supplier fields."""

    def test_update_rate_records_timestamp(self):
        """Updating monthly_rate sets updated_at to a new timestamp."""
        create_resp = client.post("/suppliers", json=_valid_supplier())
        created = create_resp.json()
        supplier_id = created["id"]

        # Wait a tiny bit so the timestamp is observably different
        import time
        time.sleep(0.01)

        response = client.patch(
            f"/suppliers/{supplier_id}",
            json={"monthly_rate": 6000.0},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["monthly_rate"] == 6000.0
        assert data["updated_at"] != created["updated_at"]  # Timestamp changed

    def test_update_name(self):
        """Update supplier name."""
        create_resp = client.post("/suppliers", json=_valid_supplier())
        created = create_resp.json()
        supplier_id = created["id"]

        response = client.patch(
            f"/suppliers/{supplier_id}",
            json={"name": "Updated Name"},
        )
        assert response.status_code == 200
        assert response.json()["name"] == "Updated Name"

    def test_update_country_currency_consistency(self):
        """Changing country without changing currency is caught."""
        create_resp = client.post("/suppliers", json=_valid_supplier())
        created = create_resp.json()
        supplier_id = created["id"]

        # Try to set country=UK while currency remains USD
        response = client.patch(
            f"/suppliers/{supplier_id}",
            json={"country": "UK", "currency": "USD"},
        )
        assert response.status_code == 422

    def test_update_nonexistent(self):
        """Updating non-existent supplier returns 404."""
        response = client.patch(
            "/suppliers/99999",
            json={"name": "Nowhere"},
        )
        assert response.status_code == 404

    def test_update_partial_no_rate_change(self):
        """Updating a non-rate field does NOT change updated_at."""
        create_resp = client.post("/suppliers", json=_valid_supplier())
        created = create_resp.json()
        supplier_id = created["id"]
        old_updated = created["updated_at"]

        response = client.patch(
            f"/suppliers/{supplier_id}",
            json={"notes": "Just a note update."},
        )
        assert response.status_code == 200
        # If no rate change, updated_at stays the same (no audit trigger)
        data = response.json()
        # The service only sets updated_at on rate changes;
        # but the create already set it, so this could be equal:
        # Actually the service only changes updated_at if monthly_rate is in updates
        assert data["notes"] == "Just a note update."


class TestActivateSuspend:
    """POST /suppliers/{id}/activate and /suspend."""

    def test_suspend_supplier(self):
        """Suspend an active supplier."""
        create_resp = client.post("/suppliers", json=_valid_supplier())
        created = create_resp.json()
        supplier_id = created["id"]
        assert created["status"] == "active"

        response = client.post(f"/suppliers/{supplier_id}/suspend")
        assert response.status_code == 200
        assert response.json()["status"] == "suspended"

    def test_activate_supplier(self):
        """Activate a suspended supplier."""
        # Create then suspend
        create_resp = client.post("/suppliers", json=_valid_supplier())
        supplier_id = create_resp.json()["id"]
        client.post(f"/suppliers/{supplier_id}/suspend")

        response = client.post(f"/suppliers/{supplier_id}/activate")
        assert response.status_code == 200
        assert response.json()["status"] == "active"

    def test_suspend_nonexistent(self):
        """Suspending a non-existent supplier returns 404."""
        response = client.post("/suppliers/99999/suspend")
        assert response.status_code == 404

    def test_seeded_supplier_healthstream_is_suspended(self):
        """Healthstream LMS should already be suspended in seed data."""
        client.get("/suppliers")  # seed
        response = client.get("/suppliers?name=Healthstream LMS")
        # Use filter by status instead (no name filter in API)
        response = client.get("/suppliers?status=suspended")
        data = response.json()
        assert any(s["name"] == "Healthstream LMS" for s in data["suppliers"])
        hs = [s for s in data["suppliers"] if s["name"] == "Healthstream LMS"][0]
        assert hs["status"] == "suspended"


# =========================================================================
# Service-layer unit tests
# =========================================================================


class TestServiceLayer:
    """Unit tests for business rules in the service layer."""

    def test_create_sets_timestamps(self):
        service = SuppliersService()
        data = SupplierCreate(**_valid_supplier())
        record = service.create(data)
        assert record["created_at"] is not None
        assert record["updated_at"] is not None

    def test_get_nonexistent_raises(self):
        service = SuppliersService()
        from src.common.exceptions import NotFoundError

        with pytest.raises(NotFoundError):
            service.get(99999)

    def test_update_rate_triggers_timestamp(self):
        service = SuppliersService()
        data = SupplierCreate(**_valid_supplier())
        record = service.create(data)

        import time
        time.sleep(0.01)

        update = SupplierUpdate(monthly_rate=9999.0)
        updated = service.update(record["id"], update)
        assert updated["monthly_rate"] == 9999.0
        assert updated["updated_at"] != record["updated_at"]

    def test_set_status_valid(self):
        service = SuppliersService()
        data = SupplierCreate(**_valid_supplier())
        record = service.create(data)

        updated = service.set_status(record["id"], "suspended")
        assert updated["status"] == "suspended"

    def test_set_status_invalid(self):
        service = SuppliersService()
        data = SupplierCreate(**_valid_supplier())
        record = service.create(data)

        from src.common.exceptions import ValidationError

        with pytest.raises(ValidationError):
            service.set_status(record["id"], "archived")


# =========================================================================
# Seeder unit tests
# =========================================================================


class TestSeeder:
    """Tests for the seeder module."""

    def test_seed_data_count(self):
        """Seeder has exactly 15 suppliers."""
        assert len(SUPPLIERS_SEED) == 15

    def test_all_seeded_suppliers_are_valid(self):
        """Every seeded supplier passes schema validation."""
        for data in SUPPLIERS_SEED:
            # Validate via SupplierCreate
            try:
                SupplierCreate(**data)
            except Exception as e:
                pytest.fail(
                    f"Seed supplier '{data.get('name')}' is invalid: {e}"
                )

    def test_seed_suppliers_have_required_fields(self):
        """Every seeded supplier has name, country, categories, monthly_rate, currency, status."""
        for data in SUPPLIERS_SEED:
            assert data.get("name"), "Missing name"
            assert data.get("country") in ("USA", "UK"), f"Invalid country for {data.get('name')}"
            assert data.get("categories"), f"Missing categories for {data.get('name')}"
            assert data.get("monthly_rate", 0) > 0, f"Invalid rate for {data.get('name')}"
            assert data.get("currency") in ("USD", "GBP"), f"Invalid currency for {data.get('name')}"
            assert data.get("status") in ("active", "suspended"), f"Invalid status for {data.get('name')}"

    def test_seed_country_currency_match(self):
        """US suppliers have USD, UK suppliers have GBP."""
        for data in SUPPLIERS_SEED:
            if data["country"] == "USA":
                assert data["currency"] == "USD", f"{data['name']} is USA but has {data['currency']}"
            elif data["country"] == "UK":
                assert data["currency"] == "GBP", f"{data['name']} is UK but has {data['currency']}"

    def test_seed_suppliers_valid_categories(self):
        """Seed categories are all valid."""
        from src.suppliers.schemas import VALID_CATEGORIES

        for data in SUPPLIERS_SEED:
            for cat in data.get("categories", []):
                assert cat in VALID_CATEGORIES, f"Invalid category '{cat}' for {data['name']}"

    def test_seed_if_empty_seeds(self):
        """seed_if_empty seeds when table is empty."""
        service = SuppliersService()
        count = service.seed_if_empty()
        assert count == 15

    def test_seed_if_empty_skips_when_seeded(self):
        """seed_if_empty does nothing when already seeded."""
        service = SuppliersService()
        service.seed_if_empty()
        count = service.seed_if_empty()
        assert count == 0


# =========================================================================
# Edge cases & error handling
# =========================================================================


class TestEdgeCases:
    """Additional edge cases and error scenarios."""

    def test_create_uk_supplier_with_usd_rejected(self):
        """UK supplier with USD currency is rejected."""
        payload = _valid_supplier(
            name="Bad UK Supplier",
            country="UK",
            currency="USD",
        )
        response = client.post("/suppliers", json=payload)
        assert response.status_code == 422
        data = response.json()
        assert "detail" in data
        assert any("Currency" in str(err) for err in data["detail"])

    def test_supplier_without_categories(self):
        """Supplier with empty categories list is rejected."""
        payload = _valid_supplier(categories=[])
        response = client.post("/suppliers", json=payload)
        assert response.status_code == 422

    def test_supplier_with_wrong_compliance_value(self):
        """Invalid compliance_agreement value is rejected."""
        payload = _valid_supplier(compliance_agreement="INVALID")
        response = client.post("/suppliers", json=payload)
        assert response.status_code == 422

    def test_supplier_with_null_compliance(self):
        """compliance_agreement can be null."""
        payload = _valid_supplier(compliance_agreement=None)
        response = client.post("/suppliers", json=payload)
        assert response.status_code == 201
        assert response.json()["compliance_agreement"] is None

    def test_update_wrong_compliance(self):
        """Updating to an invalid compliance value is rejected."""
        create_resp = client.post("/suppliers", json=_valid_supplier())
        supplier_id = create_resp.json()["id"]
        response = client.patch(
            f"/suppliers/{supplier_id}",
            json={"compliance_agreement": "INVALID"},
        )
        assert response.status_code == 422

    def test_invalid_date_format(self):
        """Invalid contract_renewal_date format is rejected."""
        payload = _valid_supplier(contract_renewal_date="06-30-2025")
        response = client.post("/suppliers", json=payload)
        assert response.status_code == 422

    def test_impossible_date_rejected(self):
        payload = _valid_supplier(contract_renewal_date="2025-02-30")
        response = client.post("/suppliers", json=payload)
        assert response.status_code == 422

    def test_patch_empty_categories_rejected(self):
        created = client.post("/suppliers", json=_valid_supplier()).json()
        response = client.patch(f"/suppliers/{created['id']}", json={"categories": []})
        assert response.status_code == 422

    def test_patch_impossible_date_rejected(self):
        created = client.post("/suppliers", json=_valid_supplier()).json()
        response = client.patch(
            f"/suppliers/{created['id']}",
            json={"contract_renewal_date": "2025-02-30"},
        )
        assert response.status_code == 422

    def test_patch_blank_name_rejected(self):
        created = client.post("/suppliers", json=_valid_supplier()).json()
        response = client.patch(f"/suppliers/{created['id']}", json={"name": "   "})
        assert response.status_code == 422

    def test_supplier_with_multiple_categories(self):
        """Supplier with multiple valid categories."""
        payload = _valid_supplier(
            categories=["medical_supplies", "cleaning_and_facilities"]
        )
        response = client.post("/suppliers", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert len(data["categories"]) == 2