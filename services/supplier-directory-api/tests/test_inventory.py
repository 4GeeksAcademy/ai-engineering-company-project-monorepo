"""
Comprehensive tests for the Inventory Management module.

Uses an in-memory SQLite database (via SQLModel) to validate all service-layer
logic, API endpoints, computed stock, oversell prevention, authentication
requirements, foreign-key enforcement, and seed data correctness.

Run with:
    cd services/supplier-directory-api
    .venv/bin/python -m pytest tests/test_inventory.py -v
"""

from __future__ import annotations

import pytest
from fastapi import HTTPException, status
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine, text

from src.app import app
from src.auth.security import create_access_token
from src.inventory.database import get_db
from src.inventory.models import InboundShipment, MedicalSupply, OutboundShipment
from src.inventory.schemas import (
    InboundShipmentCreate,
    MedicalSupplyCreate,
    MedicalSupplyUpdate,
    OutboundShipmentCreate,
)
from src.inventory.service import (
    _compute_stock,
    create_inbound_shipment,
    create_medical_supply,
    create_outbound_shipment,
    get_medical_supply,
    list_medical_supplies,
    list_orders,
    seed_inventory,
    update_medical_supply,
)


# ── Fixtures ────────────────────────────────────────────────


@pytest.fixture(name="db_session")
def fixture_db_session():
    """Create a thread-safe in-memory SQLite database and yield a session.

    Uses ``StaticPool`` + ``check_same_thread=False`` so that FastAPI's
    ``TestClient`` (which runs requests in a thread pool) can safely
    share the same in-memory database.
    """
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=False,
    )
    SQLModel.metadata.create_all(engine)
    session = Session(engine)
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(name="client")
def fixture_client(db_session: Session):
    """Return a TestClient with the inventory DB dependency overridden."""

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


@pytest.fixture(name="admin_token")
def fixture_admin_token() -> str:
    """Return a valid Bearer token for an admin user.

    Creates an admin user directly in TinyDB (matching conftest.py pattern).
    """
    from uuid import uuid4
    from passlib.hash import pbkdf2_sha256 as _hasher
    from src.auth.models import User, Profile
    from src.common.database import db

    user_id = str(uuid4())
    admin_user = User(
        id=user_id,
        email="admin@healthcore.com",
        hashed_password=_hasher.hash("testpass123"),
        role="admin",
        is_active=True,
    ).model_dump(mode="json")
    db._db.table("users").insert(admin_user)
    profile = Profile(
        id=str(uuid4()), user_id=user_id, name="Test Admin",
    ).model_dump()
    db._db.table("profiles").insert(profile)
    return create_access_token(user_id)


@pytest.fixture(name="user_token")
def fixture_user_token() -> str:
    """Return a valid Bearer token for a regular user."""
    from uuid import uuid4
    from passlib.hash import pbkdf2_sha256 as _hasher
    from src.auth.models import User, Profile
    from src.common.database import db

    user_id = str(uuid4())
    regular_user = User(
        id=user_id,
        email="user@healthcore.com",
        hashed_password=_hasher.hash("testpass123"),
        role="user",
        is_active=True,
    ).model_dump(mode="json")
    db._db.table("users").insert(regular_user)
    profile = Profile(
        id=str(uuid4()), user_id=user_id, name="Test User",
    ).model_dump()
    db._db.table("profiles").insert(profile)
    return create_access_token(user_id)


@pytest.fixture(name="sample_supply")
def fixture_sample_supply(db_session: Session) -> MedicalSupply:
    """Create and return a sample MedicalSupply."""
    supply = MedicalSupply(
        name="Test Gloves",
        sku="TEST-SKU-001",
        description="Test latex gloves",
        category="ppe",
        unit="box",
        warehouse="main",
    )
    db_session.add(supply)
    db_session.commit()
    db_session.refresh(supply)
    return supply


# ── Service-Layer Tests ─────────────────────────────────────


class TestMedicalSupplyService:
    """Tests for MedicalSupply CRUD operations."""

    def test_create_supply(self, db_session: Session):
        data = MedicalSupplyCreate(
            name="Nitrile Gloves",
            sku="HC-PPE-010",
            description="Test gloves",
            category="ppe",
            unit="box",
        )
        result = create_medical_supply(db_session, data)
        assert result.name == "Nitrile Gloves"
        assert result.sku == "HC-PPE-010"
        assert result.current_stock == 0
        assert result.id is not None

    def test_create_duplicate_sku(self, db_session: Session, sample_supply: MedicalSupply):
        data = MedicalSupplyCreate(
            name="Duplicate SKU",
            sku="TEST-SKU-001",
        )
        with pytest.raises(HTTPException) as exc:
            create_medical_supply(db_session, data)
        assert exc.value.status_code == status.HTTP_409_CONFLICT

    def test_list_supplies(self, db_session: Session, sample_supply: MedicalSupply):
        results = list_medical_supplies(db_session)
        assert len(results) >= 1
        names = [r.name for r in results]
        assert "Test Gloves" in names

    def test_list_supplies_filter_category(self, db_session: Session, sample_supply: MedicalSupply):
        results = list_medical_supplies(db_session, category="ppe")
        assert len(results) >= 1
        results = list_medical_supplies(db_session, category="medication")
        matching = [r for r in results if r.category == "medication"]
        assert len(matching) == 0

    def test_get_supply(self, db_session: Session, sample_supply: MedicalSupply):
        result = get_medical_supply(db_session, sample_supply.id)
        assert result.name == "Test Gloves"
        assert result.current_stock == 0

    def test_get_nonexistent_supply(self, db_session: Session):
        with pytest.raises(HTTPException) as exc:
            get_medical_supply(db_session, 9999)
        assert exc.value.status_code == status.HTTP_404_NOT_FOUND

    def test_update_supply(self, db_session: Session, sample_supply: MedicalSupply):
        data = MedicalSupplyUpdate(name="Updated Gloves", unit_price=15.99)
        result = update_medical_supply(db_session, sample_supply.id, data)
        assert result.name == "Updated Gloves"

    def test_update_nonexistent_supply(self, db_session: Session):
        data = MedicalSupplyUpdate(name="Nope")
        with pytest.raises(HTTPException) as exc:
            update_medical_supply(db_session, 9999, data)
        assert exc.value.status_code == status.HTTP_404_NOT_FOUND


class TestStockComputation:
    """Tests for computed stock logic (no editable stock column)."""

    def test_no_orders_returns_zero(self, db_session: Session, sample_supply: MedicalSupply):
        """Product with no orders returns stock 0."""
        stock = _compute_stock(db_session, sample_supply.id)
        assert stock == 0

    def test_inbound_only(self, db_session: Session, sample_supply: MedicalSupply):
        """Inbound 100 yields stock 100."""
        _add_inbound(db_session, sample_supply.id, 100)
        stock = _compute_stock(db_session, sample_supply.id)
        assert stock == 100

    def test_inbound_outbound_net(self, db_session: Session, sample_supply: MedicalSupply):
        """Inbound 100, outbound 35, inbound 20 yields stock 85."""
        _add_inbound(db_session, sample_supply.id, 100)
        _add_outbound(db_session, sample_supply.id, 35)
        _add_inbound(db_session, sample_supply.id, 20)
        stock = _compute_stock(db_session, sample_supply.id)
        assert stock == 85

    def test_outbound_exceeds_stock(self, db_session: Session, sample_supply: MedicalSupply):
        """Outbound 86 when stock is 85 returns 400, leaves stock 85, no order."""
        _add_inbound(db_session, sample_supply.id, 100)
        _add_outbound(db_session, sample_supply.id, 15)
        stock_before = _compute_stock(db_session, sample_supply.id)
        assert stock_before == 85

        with pytest.raises(HTTPException) as exc:
            create_outbound_shipment(
                db_session,
                OutboundShipmentCreate(
                    medical_supply_id=sample_supply.id, quantity=86
                ),
                "test-user",
            )
        assert exc.value.status_code == status.HTTP_400_BAD_REQUEST

        stock_after = _compute_stock(db_session, sample_supply.id)
        assert stock_after == 85  # unchanged

    def test_oversell_no_order_created(self, db_session: Session, sample_supply: MedicalSupply):
        """Rejected outbound request creates no order record."""
        _add_inbound(db_session, sample_supply.id, 10)
        with pytest.raises(HTTPException):
            create_outbound_shipment(
                db_session,
                OutboundShipmentCreate(
                    medical_supply_id=sample_supply.id, quantity=20
                ),
                "test-user",
            )
        # Verify no outbound records were created (only the inbound exists)
        from sqlmodel import select as _select
        outbound_count = db_session.exec(
            _select(OutboundShipment).where(
                OutboundShipment.medical_supply_id == sample_supply.id
            )
        ).all()
        assert len(outbound_count) == 0  # no outbound orders created


class TestInboundShipment:
    """Tests for inbound shipment creation."""

    def test_create_inbound(self, db_session: Session, sample_supply: MedicalSupply):
        data = InboundShipmentCreate(
            medical_supply_id=sample_supply.id,
            quantity=50,
            supplier_name="Test Supplier",
        )
        result = create_inbound_shipment(db_session, data, "user-123")
        assert result.quantity == 50
        assert result.user_uuid == "user-123"
        assert result.medical_supply_name == "Test Gloves"

    def test_inbound_nonexistent_supply(self, db_session: Session):
        data = InboundShipmentCreate(medical_supply_id=9999, quantity=10)
        with pytest.raises(HTTPException) as exc:
            create_inbound_shipment(db_session, data, "user-123")
        assert exc.value.status_code == status.HTTP_404_NOT_FOUND

    def test_inbound_zero_quantity(self, db_session: Session, sample_supply: MedicalSupply):
        """Pydantic rejects quantity=0 at the schema level."""
        import pydantic
        with pytest.raises(pydantic.ValidationError):
            InboundShipmentCreate(medical_supply_id=sample_supply.id, quantity=0)


class TestOutboundShipment:
    """Tests for outbound shipment creation."""

    def test_create_outbound(self, db_session: Session, sample_supply: MedicalSupply):
        _add_inbound(db_session, sample_supply.id, 100)
        data = OutboundShipmentCreate(
            medical_supply_id=sample_supply.id,
            quantity=30,
            destination_clinic="Test Clinic",
        )
        result = create_outbound_shipment(db_session, data, "user-456")
        assert result.quantity == 30
        assert result.user_uuid == "user-456"
        assert result.destination_clinic == "Test Clinic"
        assert result.medical_supply_name == "Test Gloves"

    def test_outbound_nonexistent_supply(self, db_session: Session):
        data = OutboundShipmentCreate(medical_supply_id=9999, quantity=10)
        with pytest.raises(HTTPException) as exc:
            create_outbound_shipment(db_session, data, "user-456")
        assert exc.value.status_code == status.HTTP_404_NOT_FOUND

    def test_outbound_insufficient_stock(self, db_session: Session, sample_supply: MedicalSupply):
        _add_inbound(db_session, sample_supply.id, 5)
        data = OutboundShipmentCreate(
            medical_supply_id=sample_supply.id, quantity=10
        )
        with pytest.raises(HTTPException) as exc:
            create_outbound_shipment(db_session, data, "user-456")
        assert exc.value.status_code == status.HTTP_400_BAD_REQUEST


class TestOrderHistory:
    """Tests for order listing."""

    def test_list_orders_empty(self, db_session: Session):
        result = list_orders(db_session)
        assert result["total"] == 0
        assert result["inbound"] == []
        assert result["outbound"] == []

    def test_list_orders_with_data(self, db_session: Session, sample_supply: MedicalSupply):
        _add_inbound(db_session, sample_supply.id, 100)
        _add_outbound(db_session, sample_supply.id, 30)
        result = list_orders(db_session)
        assert result["total"] == 2
        assert len(result["inbound"]) == 1
        assert len(result["outbound"]) == 1

    def test_list_orders_filter_by_supply(self, db_session: Session, sample_supply: MedicalSupply):
        _add_inbound(db_session, sample_supply.id, 100)
        result = list_orders(db_session, medical_supply_id=sample_supply.id)
        assert result["total"] >= 1


class TestSeedData:
    """Tests for the inventory seed data."""

    def test_seed_creates_records(self, db_session: Session):
        result = seed_inventory(db_session, "seed-user")
        assert result["medical_supplies"] == 8
        assert result["inbound"] == 8
        assert result["outbound"] == 10

    def test_seed_is_idempotent(self, db_session: Session):
        first = seed_inventory(db_session, "seed-user")
        assert first["medical_supplies"] == 8
        second = seed_inventory(db_session, "seed-user")
        assert second["medical_supplies"] == 0
        assert second["inbound"] == 0
        assert second["outbound"] == 0

    def test_seed_stock_values(self, db_session: Session):
        """Verify GET /inventory/products shows the expected net stock for every seed case."""
        seed_inventory(db_session, "seed-user")

        # Check specific expected stock values
        supplies = list_medical_supplies(db_session)
        stock_map = {s.sku: s.current_stock for s in supplies}

        # HC-PPE-001: inbound 50, outbound 15+10=25 => stock 25
        assert stock_map["HC-PPE-001"] == 25, f"Expected 25, got {stock_map['HC-PPE-001']}"
        # HC-PPE-002: inbound 100, outbound 30+20=50 => stock 50
        assert stock_map["HC-PPE-002"] == 50, f"Expected 50, got {stock_map['HC-PPE-002']}"
        # HC-PPE-003: inbound 20, outbound 5 => stock 15
        assert stock_map["HC-PPE-003"] == 15, f"Expected 15, got {stock_map['HC-PPE-003']}"
        # HC-SUP-001: inbound 80, outbound 25 => stock 55
        assert stock_map["HC-SUP-001"] == 55, f"Expected 55, got {stock_map['HC-SUP-001']}"
        # HC-DIAG-001: inbound 30, outbound 10 => stock 20
        assert stock_map["HC-DIAG-001"] == 20, f"Expected 20, got {stock_map['HC-DIAG-001']}"
        # HC-DIAG-002: inbound 40, outbound 5 => stock 35
        assert stock_map["HC-DIAG-002"] == 35, f"Expected 35, got {stock_map['HC-DIAG-002']}"
        # HC-SUP-002: inbound 60, outbound 20 => stock 40
        assert stock_map["HC-SUP-002"] == 40, f"Expected 40, got {stock_map['HC-SUP-002']}"
        # HC-SUP-003: inbound 25, outbound 5 => stock 20
        assert stock_map["HC-SUP-003"] == 20, f"Expected 20, got {stock_map['HC-SUP-003']}"


# ── API Endpoint Tests ──────────────────────────────────────


class TestAPIProducts:
    """Tests for /inventory/products endpoints."""

    def test_list_products_empty(self, client: TestClient):
        response = client.get("/inventory/products")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert data["items"] == []

    def test_create_product_unauthenticated(self, client: TestClient):
        response = client.post(
            "/inventory/products",
            json={"name": "Test", "sku": "TST-001"},
        )
        assert response.status_code == 401

    def test_create_product_authenticated(self, client: TestClient, admin_token: str):
        response = client.post(
            "/inventory/products",
            json={"name": "API Test Gloves", "sku": "API-SKU-001", "category": "ppe"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "API Test Gloves"
        assert data["current_stock"] == 0

    def test_get_product(self, client: TestClient, admin_token: str):
        # Create first
        create_resp = client.post(
            "/inventory/products",
            json={"name": "Get Test", "sku": "GET-SKU-001"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        product_id = create_resp.json()["id"]

        response = client.get(f"/inventory/products/{product_id}")
        assert response.status_code == 200
        assert response.json()["name"] == "Get Test"

    def test_get_nonexistent_product(self, client: TestClient):
        response = client.get("/inventory/products/9999")
        assert response.status_code == 404

    def test_update_product(self, client: TestClient, admin_token: str):
        create_resp = client.post(
            "/inventory/products",
            json={"name": "Update Test", "sku": "UPD-SKU-001"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        product_id = create_resp.json()["id"]

        response = client.patch(
            f"/inventory/products/{product_id}",
            json={"name": "Updated Name"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        assert response.json()["name"] == "Updated Name"

    def test_duplicate_sku_rejected(self, client: TestClient, admin_token: str):
        client.post(
            "/inventory/products",
            json={"name": "Original", "sku": "DUP-SKU"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        response = client.post(
            "/inventory/products",
            json={"name": "Duplicate", "sku": "DUP-SKU"},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 409


class TestAPIOrders:
    """Tests for /inventory/orders endpoints."""

    def test_create_inbound(self, client: TestClient, admin_token: str):
        # Create a product first
        prod = client.post(
            "/inventory/products",
            json={"name": "Order Test", "sku": "ORD-SKU-001"},
            headers={"Authorization": f"Bearer {admin_token}"},
        ).json()

        response = client.post(
            "/inventory/orders/inbound",
            json={"medical_supply_id": prod["id"], "quantity": 100},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 201
        data = response.json()
        assert data["quantity"] == 100
        import uuid as _uuid
        assert _uuid.UUID(data["user_uuid"])  # valid UUID

    def test_create_inbound_unauthenticated(self, client: TestClient):
        response = client.post(
            "/inventory/orders/inbound",
            json={"medical_supply_id": 1, "quantity": 10},
        )
        assert response.status_code == 401

    def test_create_outbound(self, client: TestClient, admin_token: str):
        prod = client.post(
            "/inventory/products",
            json={"name": "Outbound Test", "sku": "OUT-SKU-001"},
            headers={"Authorization": f"Bearer {admin_token}"},
        ).json()
        # Add stock
        client.post(
            "/inventory/orders/inbound",
            json={"medical_supply_id": prod["id"], "quantity": 50},
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        response = client.post(
            "/inventory/orders/outbound",
            json={"medical_supply_id": prod["id"], "quantity": 20},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 201
        assert response.json()["quantity"] == 20

    def test_outbound_insufficient_stock(self, client: TestClient, admin_token: str):
        prod = client.post(
            "/inventory/products",
            json={"name": "Low Stock", "sku": "LOW-SKU-001"},
            headers={"Authorization": f"Bearer {admin_token}"},
        ).json()
        client.post(
            "/inventory/orders/inbound",
            json={"medical_supply_id": prod["id"], "quantity": 5},
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        response = client.post(
            "/inventory/orders/outbound",
            json={"medical_supply_id": prod["id"], "quantity": 10},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 400
        assert "Insufficient stock" in response.json()["detail"]

    def test_list_orders(self, client: TestClient, admin_token: str):
        response = client.get("/inventory/orders")
        assert response.status_code == 200
        data = response.json()
        assert "inbound" in data
        assert "outbound" in data

    def test_outbound_rejected_creates_no_order(self, client: TestClient, admin_token: str):
        """Verify rejected outbound does not create an order record."""
        prod = client.post(
            "/inventory/products",
            json={"name": "No Order Left", "sku": "NOORD-001"},
            headers={"Authorization": f"Bearer {admin_token}"},
        ).json()
        client.post(
            "/inventory/orders/inbound",
            json={"medical_supply_id": prod["id"], "quantity": 10},
            headers={"Authorization": f"Bearer {admin_token}"},
        )

        # Try outbound that exceeds stock — should be rejected with 400
        response = client.post(
            "/inventory/orders/outbound",
            json={"medical_supply_id": prod["id"], "quantity": 20},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 400

        # Verify no outbound orders were created by the failed attempt
        orders = client.get("/inventory/orders").json()
        outbound_for_product = [
            o for o in orders["outbound"]
            if o["medical_supply_id"] == prod["id"]
        ]
        assert len(outbound_for_product) == 0


class TestAPISeed:
    """Tests for the /inventory/seed endpoint."""

    def test_seed_endpoint(self, client: TestClient, admin_token: str):
        response = client.post(
            "/inventory/seed",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["medical_supplies"] == 8

    def test_seed_idempotent(self, client: TestClient, admin_token: str):
        client.post("/inventory/seed", headers={"Authorization": f"Bearer {admin_token}"})
        response = client.post(
            "/inventory/seed",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert response.status_code == 200
        assert response.json()["medical_supplies"] == 0

    def test_seed_unauthenticated(self, client: TestClient):
        response = client.post("/inventory/seed")
        assert response.status_code == 401


class TestAuthRequirements:
    """Tests that write endpoints require authentication."""

    def test_create_product_no_auth(self, client: TestClient):
        assert client.post("/inventory/products", json={"name": "X", "sku": "X"}).status_code == 401

    def test_create_inbound_no_auth(self, client: TestClient):
        assert client.post("/inventory/orders/inbound", json={"medical_supply_id": 1, "quantity": 1}).status_code == 401

    def test_create_outbound_no_auth(self, client: TestClient):
        assert client.post("/inventory/orders/outbound", json={"medical_supply_id": 1, "quantity": 1}).status_code == 401

    def test_update_product_no_auth(self, client: TestClient):
        assert client.patch("/inventory/products/1", json={"name": "X"}).status_code == 401

    def test_seed_no_auth(self, client: TestClient):
        assert client.post("/inventory/seed").status_code == 401

    def test_list_products_public(self, client: TestClient):
        """GET /inventory/products should be public (no auth required)."""
        assert client.get("/inventory/products").status_code == 200

    def test_get_product_public(self, client: TestClient):
        """GET /inventory/products/{id} should be public."""
        assert client.get("/inventory/products/1").status_code == 404  # not found, but not 401

    def test_list_orders_public(self, client: TestClient):
        """GET /inventory/orders should be public."""
        assert client.get("/inventory/orders").status_code == 200


class TestForeignKeyConstraint:
    """Tests database-level foreign key enforcement.

    Note: SQLite does not enforce foreign keys by default. The fixture
    enables ``PRAGMA foreign_keys = ON`` to test DB-level enforcement.
    """

    @pytest.fixture(autouse=True)
    def _enable_fk(self, db_session: Session):
        """Enable foreign key enforcement for this test class."""
        db_session.exec(text("PRAGMA foreign_keys = ON"))

    def test_inbound_bad_foreign_key(self, db_session: Session):
        """Inbound referencing nonexistent supply should fail at DB level."""
        from sqlalchemy.exc import IntegrityError
        shipment = InboundShipment(
            medical_supply_id=9999,
            quantity=10,
            user_uuid="test",
        )
        db_session.add(shipment)
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()

    def test_outbound_bad_foreign_key(self, db_session: Session):
        """Outbound referencing nonexistent supply should fail at DB level."""
        from sqlalchemy.exc import IntegrityError
        shipment = OutboundShipment(
            medical_supply_id=9999,
            quantity=10,
            user_uuid="test",
        )
        db_session.add(shipment)
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()


# ── Helpers ─────────────────────────────────────────────────


def _add_inbound(db_session: Session, supply_id: int, quantity: int) -> InboundShipment:
    """Helper to add an inbound shipment directly."""
    shipment = InboundShipment(
        medical_supply_id=supply_id,
        quantity=quantity,
        user_uuid="test-helper",
        supplier_name="Helper Supplier",
    )
    db_session.add(shipment)
    db_session.commit()
    db_session.refresh(shipment)
    return shipment


def _add_outbound(db_session: Session, supply_id: int, quantity: int) -> OutboundShipment:
    """Helper to add an outbound shipment directly."""
    shipment = OutboundShipment(
        medical_supply_id=supply_id,
        quantity=quantity,
        user_uuid="test-helper",
        destination_clinic="Helper Clinic",
    )
    db_session.add(shipment)
    db_session.commit()
    db_session.refresh(shipment)
    return shipment
