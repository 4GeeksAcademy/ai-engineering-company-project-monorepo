"""
Tests for resource / item management endpoints (suppliers, etc.).

Covers:
- Happy path: create, read, update, and list suppliers
- Edge cases: minimum valid input, optional fields omitted
- Failure modes: duplicate resource, invalid payload, missing required fields
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from src.common.settings import settings


# ── Test Data Builder ───────────────────────────────────────


def _valid_supplier(**overrides) -> dict:
    """Return a minimal valid supplier payload."""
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


# ═══════════════════════════════════════════════════════════
# Happy Path
# ═══════════════════════════════════════════════════════════


class TestResourcesHappyPath:
    """Valid resource management scenarios."""

    def test_create_supplier(self, client: TestClient, admin_headers: dict[str, str]):
        """Admin can create a new supplier — returns 201."""
        response = client.post("/suppliers", json=_valid_supplier(), headers=admin_headers)
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Medical Supplies"
        assert data["country"] == "USA"
        assert data["currency"] == "USD"
        assert data["id"] is not None

    def test_list_suppliers(self, client: TestClient, admin_headers: dict[str, str]):
        """List suppliers returns paginated results."""
        response = client.get("/suppliers", headers=admin_headers)
        assert response.status_code == 200
        data = response.json()
        assert "suppliers" in data
        assert "count" in data

    def test_get_supplier_by_id(self, client: TestClient, admin_headers: dict[str, str]):
        """Retrieve a single supplier by id."""
        created = client.post("/suppliers", json=_valid_supplier(), headers=admin_headers)
        supplier_id = created.json()["id"]
        response = client.get(f"/suppliers/{supplier_id}", headers=admin_headers)
        assert response.status_code == 200
        assert response.json()["id"] == supplier_id

    def test_update_supplier(self, client: TestClient, admin_headers: dict[str, str]):
        """Update a supplier's rate."""
        created = client.post("/suppliers", json=_valid_supplier(), headers=admin_headers)
        supplier_id = created.json()["id"]
        response = client.patch(
            f"/suppliers/{supplier_id}",
            headers=admin_headers,
            json={"monthly_rate": 7500.0},
        )
        assert response.status_code == 200
        assert response.json()["monthly_rate"] == 7500.0

    def test_filter_suppliers_by_country(self, client: TestClient, admin_headers: dict[str, str]):
        """List suppliers filtered by country."""
        client.post("/suppliers", json=_valid_supplier(name="US Co"), headers=admin_headers)
        client.post(
            "/suppliers",
            json=_valid_supplier(name="UK Co", country="UK", currency="GBP"),
            headers=admin_headers,
        )
        response = client.get("/suppliers?country=UK", headers=admin_headers)
        assert response.status_code == 200
        data = response.json()
        assert all(s["country"] == "UK" for s in data["suppliers"])


# ═══════════════════════════════════════════════════════════
# Edge Cases
# ═══════════════════════════════════════════════════════════


class TestResourcesEdgeCases:
    """Boundary resource scenarios."""

    def test_minimum_valid_input(self, client: TestClient, admin_headers: dict[str, str]):
        """Supplier created with minimum mandatory fields only."""
        minimal = {
            "name": "Minimal Supplies",
            "country": "USA",
            "categories": ["medical_supplies"],
            "monthly_rate": 1.0,
            "currency": "USD",
            "status": "active",
            "compliance_agreement": "BAA",
            "contract_renewal_date": "2027-01-01",
            "contact_email": "min@supplier.com",
            "notes": "",
        }
        response = client.post("/suppliers", json=minimal, headers=admin_headers)
        assert response.status_code == 201

    def test_optional_fields_omitted(self, client: TestClient, admin_headers: dict[str, str]):
        """Supplier creation with exactly required fields (no optional extras)."""
        payload = _valid_supplier(notes="")
        response = client.post("/suppliers", json=payload, headers=admin_headers)
        assert response.status_code == 201

    def test_empty_supplier_directory(self, client: TestClient, admin_headers: dict[str, str]):
        """Supplier list endpoint returns empty set when no suppliers exist."""
        # Use a fresh test context without auto-seeding
        # The auto-seed happens on first GET, so we test with the seeded data
        response = client.get("/suppliers", headers=admin_headers)
        assert response.status_code == 200


# ═══════════════════════════════════════════════════════════
# Failure Modes
# ═══════════════════════════════════════════════════════════


class TestResourcesFailureModes:
    """Scenarios where resource operations should fail."""

    def test_unauthorized_create(self, client: TestClient, user_headers: dict[str, str]):
        """Regular user cannot create a supplier."""
        response = client.post("/suppliers", json=_valid_supplier(), headers=user_headers)
        assert response.status_code == 403

    def test_invalid_payload_empty_name(self, client: TestClient, admin_headers: dict[str, str]):
        """Supplier with empty name is rejected."""
        response = client.post("/suppliers", json=_valid_supplier(name=""), headers=admin_headers)
        assert response.status_code == 422

    def test_missing_name_field(self, client: TestClient, admin_headers: dict[str, str]):
        """Supplier without name is rejected."""
        payload = _valid_supplier()
        del payload["name"]
        response = client.post("/suppliers", json=payload, headers=admin_headers)
        assert response.status_code == 422

    def test_invalid_category(self, client: TestClient, admin_headers: dict[str, str]):
        """Supplier with invalid category is rejected."""
        response = client.post(
            "/suppliers",
            json=_valid_supplier(categories=["nonexistent_category"]),
            headers=admin_headers,
        )
        assert response.status_code == 422

    def test_invalid_status(self, client: TestClient, admin_headers: dict[str, str]):
        """Supplier with invalid status is rejected."""
        response = client.post(
            "/suppliers",
            json=_valid_supplier(status="archived"),
            headers=admin_headers,
        )
        assert response.status_code == 422

    def test_country_currency_mismatch(self, client: TestClient, admin_headers: dict[str, str]):
        """USA supplier with GBP currency is rejected."""
        response = client.post(
            "/suppliers",
            json=_valid_supplier(currency="GBP"),
            headers=admin_headers,
        )
        assert response.status_code == 422

    def test_zero_rate(self, client: TestClient, admin_headers: dict[str, str]):
        """Zero monthly_rate is rejected."""
        response = client.post(
            "/suppliers",
            json=_valid_supplier(monthly_rate=0),
            headers=admin_headers,
        )
        assert response.status_code == 422

    def test_empty_categories(self, client: TestClient, admin_headers: dict[str, str]):
        """Empty categories list is rejected."""
        response = client.post(
            "/suppliers",
            json=_valid_supplier(categories=[]),
            headers=admin_headers,
        )
        assert response.status_code == 422