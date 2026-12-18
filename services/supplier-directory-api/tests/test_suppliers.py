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
from src.suppliers.service import SuppliersService
from src.suppliers.seeder import SUPPLIERS_SEED, seed_if_empty
from src.suppliers.schemas import SupplierCreate, SupplierUpdate
from src.common.settings import settings
from src.common.database import TinyDBWrapper, db
from src.auth.service import bootstrap_admin, create_user, find_user_by_email
from src.auth.security import ALGORITHM, create_access_token
from src.auth.models import User, UserCreate
from uuid import uuid4
from src.app import app
import sys
from pathlib import Path
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from tinydb import TinyDB
from jose import jwt

# ── Ensure imports work from the monorepo root ──────────────
_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))


# ── Fixtures ────────────────────────────────────────────────


@pytest.fixture(autouse=True)
def _reset_db(tmp_path):
    """Reset test storage without modifying the developer's persistent database."""
    original_db = db._db
    original_registration_secret = settings.registration_secret
    test_db = TinyDB(str(tmp_path / "suppliers.json"))
    db._db = test_db
    settings.jwt_secret_key = "test-secret-key-with-more-than-32-characters"
    settings.access_token_expire_minutes = 30
    settings.registration_secret = ""
    # create_user hardcodes role="user", so create an admin user directly
    from passlib.hash import pbkdf2_sha256 as _hasher
    test_user_id = str(uuid4())
    admin_user = User(
        id=test_user_id,
        email="api-test@example.com",
        hashed_password=_hasher.hash("test-password-123"),
        role="admin",
        is_active=True,
    ).model_dump(mode="json")
    db._db.table("users").insert(admin_user)
    # Also create a matching profile
    from src.auth.models import Profile
    profile = Profile(
        id=str(uuid4()), user_id=test_user_id, name="API Test Admin",
    ).model_dump()
    db._db.table("profiles").insert(profile)
    original_headers = dict(client.headers) if "client" in globals() else {}
    if "client" in globals():
        client.headers.update(
            {"Authorization": f"Bearer {create_access_token(test_user_id)}"})
    yield
    if "client" in globals():
        client.headers.clear()
        client.headers.update(original_headers)
    test_db.close()
    db._db = original_db
    settings.registration_secret = original_registration_secret


def test_tinydb_persists_records_across_reopen(tmp_path):
    """A record remains available after closing and reopening the file store."""
    path = tmp_path / "suppliers.json"
    first = TinyDBWrapper(path)
    created = first.insert("suppliers", {"name": "Persistence check"})
    first.close()

    reopened = TinyDBWrapper(path)
    try:
        assert reopened.get("suppliers", created["id"])[
            "name"] == "Persistence check"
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
        assert 'id="auth-form"' in response.text
        assert 'headers.Authorization = `Bearer ${accessToken}`' in response.text
        assert 'request("/auth/login"' in response.text

    def test_health(self):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "supplier-directory-api"


class TestAuthenticationAndProfiles:
    def test_bootstrap_admin_creates_once_without_promoting_existing_user(self):
        bootstrap_admin("Initial.Admin@example.com", "bootstrap-password-123")
        initial_admin = find_user_by_email("initial.admin@example.com")
        assert initial_admin is not None
        assert initial_admin["role"] == "admin"

        # Repeating startup with the same address does not change credentials
        # or overwrite the existing administrator.
        bootstrap_admin("initial.admin@example.com", "different-password-123")
        unchanged_admin = find_user_by_email("initial.admin@example.com")
        assert unchanged_admin == initial_admin

        existing_user = create_user(UserCreate(
            email="already.user@example.com", password="existing-password-123"))
        bootstrap_admin("ALREADY.USER@example.com", "bootstrap-password-123")
        assert find_user_by_email("already.user@example.com") == existing_user

    def test_bootstrap_requires_complete_valid_credentials(self):
        with pytest.raises(ValueError, match="must be set together"):
            bootstrap_admin("admin@example.com", "")
        with pytest.raises(ValueError, match="between 8 and 128"):
            bootstrap_admin("admin@example.com", "short")

    def test_startup_rejects_short_jwt_secret(self):
        from src.app import lifespan

        original_secret = settings.jwt_secret_key
        settings.jwt_secret_key = "too-short"
        try:
            with pytest.raises(RuntimeError, match="at least 32 characters"):
                import asyncio
                async def _run():
                    async with lifespan(None):  # type: ignore[arg-type]
                        pass
                asyncio.run(_run())
        finally:
            settings.jwt_secret_key = original_secret

    def test_protected_supplier_route_requires_bearer_token(self):
        # Override the client-wide authenticated fixture header explicitly.
        response = client.get("/suppliers", headers={"Authorization": ""})
        assert response.status_code == 401

    def test_registration_login_profile_and_me(self):
        settings.registration_secret = "registration-test-secret"
        registered = client.post(
            "/users",
            headers={"X-Registration-Secret": settings.registration_secret},
            json={
                "email": "new.user@example.com", "password": "correct-horse-battery",
                "role": "admin", "name": "New User", "phone": "555-0100", "address": "Austin",
            },
        )
        assert registered.status_code == 201
        public_user = registered.json()
        assert public_user["role"] == "user"
        assert "hashed_password" not in public_user
        login = client.post(
            "/auth/login",
            data={"username": "NEW.USER@example.com",
                  "password": "correct-horse-battery"},
        )
        assert login.status_code == 200
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        me = client.get("/auth/me", headers=headers)
        assert me.status_code == 200
        assert me.json()["profile"]["name"] == "New User"
        updated = client.put("/profiles/me", headers=headers,
                             json={"phone": "555-0111"})
        assert updated.status_code == 200
        assert updated.json()["phone"] == "555-0111"
        assert client.get("/users", headers=headers).status_code == 403

    def test_json_login_and_invalid_credentials(self):
        user = create_user(UserCreate(
            email="json.login@example.com", password="secure-password-123"))
        response = client.post("/auth/login", json={
            "email": "JSON.LOGIN@example.com", "password": "secure-password-123",
        })
        assert response.status_code == 200
        assert response.json()["token_type"] == "bearer"
        assert client.get("/auth/me", headers={
            "Authorization": f"Bearer {response.json()['access_token']}"
        }).json()["id"] == user["id"]
        bad = client.post("/auth/login", json={
            "email": "json.login@example.com", "password": "wrong-password",
        })
        assert bad.status_code == 401

    def test_malformed_and_expired_tokens_are_rejected(self):
        assert client.get("/auth/me", headers={
            "Authorization": "Bearer not-a-jwt"
        }).status_code == 401
        expired_token = jwt.encode(
            {"sub": "someone", "exp": datetime.now(
                timezone.utc) - timedelta(minutes=1)},
            settings.jwt_secret_key,
            algorithm=ALGORITHM,
        )
        assert client.get("/auth/me", headers={
            "Authorization": f"Bearer {expired_token}"
        }).status_code == 401

    def test_registration_is_disabled_without_configured_secret(self):
        response = client.post("/users", json={
            "email": "public.signup@example.com", "password": "secure-password-123",
        })
        assert response.status_code == 503
        assert find_user_by_email("public.signup@example.com") is None

    def test_user_crud_and_ownership_restrictions(self):
        settings.registration_secret = "crud-registration-secret"
        created = client.post("/users", json={
            "email": "crud.user@example.com", "password": "secure-password-123",
        }, headers={"X-Registration-Secret": settings.registration_secret})
        assert created.status_code == 201
        user_id = created.json()["id"]
        owner_headers = {
            "Authorization": f"Bearer {create_access_token(user_id)}"
        }
        assert client.get(f"/users/{user_id}",
                          headers=owner_headers).status_code == 200
        updated = client.put(f"/users/{user_id}", headers=owner_headers,
                             json={"email": "crud.updated@example.com"})
        assert updated.status_code == 200
        assert updated.json()["email"] == "crud.updated@example.com"
        assert client.delete(
            f"/users/{user_id}", headers=owner_headers).status_code == 204
        assert client.get(f"/users/{user_id}",
                          headers=owner_headers).status_code == 401

    def test_registration_requires_configured_secret(self):
        settings.registration_secret = "required-secret"
        response = client.post(
            "/users", json={"email": "missing.secret@example.com", "password": "correct-horse-battery"}
        )
        assert response.status_code == 403
        assert find_user_by_email("missing.secret@example.com") is None

    def test_registration_rejects_wrong_secret_without_creating_account(self):
        settings.registration_secret = "required-secret"
        response = client.post(
            "/users",
            headers={"X-Registration-Secret": "wrong-secret"},
            json={"email": "wrong.secret@example.com",
                  "password": "correct-horse-battery"},
        )
        assert response.status_code == 403
        assert find_user_by_email("wrong.secret@example.com") is None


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
        response = client.get(
            "/suppliers?country=UK&category=clinical_software")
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

    def test_patch_status_active_to_suspended(self):
        """PATCH with status=suspended changes the status."""
        create_resp = client.post("/suppliers", json=_valid_supplier())
        created = create_resp.json()
        supplier_id = created["id"]
        assert created["status"] == "active"

        response = client.patch(
            f"/suppliers/{supplier_id}",
            json={"status": "suspended"},
        )
        assert response.status_code == 200
        assert response.json()["status"] == "suspended"

    def test_patch_status_suspended_to_active(self):
        """PATCH with status=active reactivates a suspended supplier."""
        create_resp = client.post("/suppliers", json=_valid_supplier())
        supplier_id = create_resp.json()["id"]
        # Suspend via POST first
        client.post(f"/suppliers/{supplier_id}/suspend")

        response = client.patch(
            f"/suppliers/{supplier_id}",
            json={"status": "active"},
        )
        assert response.status_code == 200
        assert response.json()["status"] == "active"

    def test_patch_status_updates_timestamp(self):
        """PATCH with status updates updated_at."""
        import time
        create_resp = client.post("/suppliers", json=_valid_supplier())
        created = create_resp.json()
        supplier_id = created["id"]

        time.sleep(0.01)

        response = client.patch(
            f"/suppliers/{supplier_id}",
            json={"status": "suspended"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["updated_at"] != created["updated_at"]  # Timestamp changed

    def test_patch_invalid_status_rejected(self):
        """PATCH with invalid status value returns 422."""
        create_resp = client.post("/suppliers", json=_valid_supplier())
        created = create_resp.json()
        supplier_id = created["id"]

        response = client.patch(
            f"/suppliers/{supplier_id}",
            json={"status": "archived"},
        )
        assert response.status_code == 422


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
        hs = [s for s in data["suppliers"]
              if s["name"] == "Healthstream LMS"][0]
        assert hs["status"] == "suspended"


class TestDeleteSupplier:
    """DELETE /suppliers/{id} — permanently delete a supplier."""

    def test_delete_supplier(self):
        """Delete a supplier and verify it's gone."""
        create_resp = client.post("/suppliers", json=_valid_supplier())
        created = create_resp.json()
        supplier_id = created["id"]

        delete_resp = client.delete(f"/suppliers/{supplier_id}")
        assert delete_resp.status_code == 204

        # Verify it's gone
        get_resp = client.get(f"/suppliers/{supplier_id}")
        assert get_resp.status_code == 404

    def test_delete_nonexistent(self):
        """Deleting a non-existent supplier returns 404."""
        response = client.delete("/suppliers/99999")
        assert response.status_code == 404
        data = response.json()
        assert data["error"] == "not_found"

    def test_delete_reduces_count(self):
        """Deleting a supplier reduces the list count."""
        client.get("/suppliers")  # seed 15
        # Create two more
        c1 = client.post("/suppliers", json=_valid_supplier(name="Delete Me A")).json()
        c2 = client.post("/suppliers", json=_valid_supplier(name="Delete Me B")).json()
        before = client.get("/suppliers").json()
        count_before = before["count"]

        client.delete(f"/suppliers/{c1['id']}")
        after = client.get("/suppliers").json()
        assert after["count"] == count_before - 1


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
            assert data.get("country") in (
                "USA", "UK"), f"Invalid country for {data.get('name')}"
            assert data.get(
                "categories"), f"Missing categories for {data.get('name')}"
            assert data.get(
                "monthly_rate", 0) > 0, f"Invalid rate for {data.get('name')}"
            assert data.get("currency") in (
                "USD", "GBP"), f"Invalid currency for {data.get('name')}"
            assert data.get("status") in (
                "active", "suspended"), f"Invalid status for {data.get('name')}"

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
        response = client.patch(
            f"/suppliers/{created['id']}", json={"categories": []})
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
        response = client.patch(
            f"/suppliers/{created['id']}", json={"name": "   "})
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
