import importlib
import secrets
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, Session, create_engine

from services.api.auth import storage
from services.api.auth.security import create_access_token
from services.api.main import app
from services.database import get_db
from services.models import Ingredient
from services.product_cache import ProductCache, product_cache
from services.routers import inventory


@pytest.fixture
def environment(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("AUTH_DB_PATH", str(tmp_path / "auth.json"))
    monkeypatch.setenv("SUPPLIERS_DB_PATH", str(tmp_path / "suppliers.json"))
    monkeypatch.setenv("JWT_SECRET_KEY", secrets.token_urlsafe(32))
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all([
            Ingredient(id=1, name="CO", sku="CO-1", unit="kg",
                       category="meat", country="CO"),
            Ingredient(id=2, name="US", sku="US-1", unit="kg",
                       category="meat", country="US"),
        ])
        session.commit()

    def isolated_db():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = isolated_db
    first = storage.create_user("first@example.invalid", "unused", "First")
    second = storage.create_user("second@example.invalid", "unused", "Second")
    headers = [
        {"Authorization": f"Bearer {create_access_token(user['id'])}"}
        for user in (first, second)
    ]
    try:
        with TestClient(app) as client:
            yield client, headers, first
    finally:
        app.dependency_overrides.clear()
        product_cache.clear()
        engine.dispose()


def test_cache_filter_and_user_separation(environment, monkeypatch):
    client, headers, _ = environment
    original = inventory.load_products
    calls = []

    def counted(db, country):
        calls.append(country)
        return original(db, country)

    monkeypatch.setattr(inventory, "load_products", counted)
    for _ in range(2):
        assert len(client.get("/inventory/products",
                   headers=headers[0]).json()) == 2
        assert len(client.get("/inventory/products?country=CO",
                   headers=headers[0]).json()) == 1
    assert len(client.get("/inventory/products?country=US",
               headers=headers[0]).json()) == 1
    assert len(client.get("/inventory/products",
               headers=headers[1]).json()) == 2
    assert calls == [None, "CO", "US", None]
    assert client.get("/inventory/products?country=XX",
                      headers=headers[0]).status_code == 422


def test_authentication_checked_on_hits_and_errors_not_cached(environment, monkeypatch):
    client, headers, first = environment
    original = inventory.load_product
    calls = []

    def counted(db, product_id):
        calls.append(product_id)
        return original(db, product_id)

    monkeypatch.setattr(inventory, "load_product", counted)
    assert client.get("/inventory/products/1",
                      headers=headers[0]).status_code == 200
    assert client.get("/inventory/products/1",
                      headers=headers[0]).status_code == 200
    assert client.get("/inventory/products/1",
                      headers=headers[1]).status_code == 200
    assert calls == [1, 1]
    assert client.get("/inventory/products/1").status_code == 401
    assert client.get("/inventory/products/1",
                      headers={"Authorization": "Bearer invalid"}).status_code == 401
    for _ in range(2):
        assert client.get("/inventory/products/999",
                          headers=headers[0]).status_code == 404
    assert calls == [1, 1, 999, 999]
    storage.update_user(first["id"], {"is_active": False})
    assert client.get("/inventory/products/1",
                      headers=headers[0]).status_code == 401


def test_expiration_and_capacity(monkeypatch):
    module = importlib.import_module("services.product_cache")
    clock = [100.0]
    monkeypatch.setattr(module, "monotonic", lambda: clock[0])
    cache = ProductCache(ttl=30, max_entries=2)
    calls = []

    def load():
        calls.append(1)
        return [len(calls)]

    assert cache.get_or_load("first", load) == [1]
    assert cache.get_or_load("first", load) == [1]
    clock[0] += 30
    assert cache.get_or_load("first", load) == [2]
    cache.get_or_load("second", load)
    cache.get_or_load("third", load)
    assert len(cache._entries) == 2
    assert "first" not in cache._entries
    value = cache.get_or_load("third", load)
    value.append(99)
    assert 99 not in cache.get_or_load("third", load)


def test_write_invalidation_and_failed_writes(environment):
    client, headers, _ = environment
    auth = headers[0]
    for path in ("/inventory/products", "/inventory/products?country=CO", "/inventory/products/1"):
        assert client.get(path, headers=auth).status_code == 200
    assert len(product_cache._entries) == 3
    invalid = client.post("/inventory/orders/outbound", headers=auth, json={
        "ingredient_id": 1, "quantity": 1, "reason": "consumption", "location_id": 1,
    })
    assert invalid.status_code == 400
    assert len(product_cache._entries) == 3
    inbound = client.post("/inventory/orders/inbound", headers=auth, json={
        "ingredient_id": 1, "quantity": 8, "supplier_name": "Test", "location_id": 1,
    })
    assert inbound.status_code == 201
    assert not product_cache._entries
    assert client.get("/inventory/products/1",
                      headers=auth).json()["current_stock"] == 8
    assert client.get("/inventory/products",
                      headers=auth).json()[0]["current_stock"] == 8
    outbound = client.post("/inventory/orders/outbound", headers=auth, json={
        "ingredient_id": 1, "quantity": 3, "reason": "consumption", "location_id": 1,
    })
    assert outbound.status_code == 201
    assert not product_cache._entries
    assert client.get("/inventory/products/1",
                      headers=auth).json()["current_stock"] == 5
    assert client.get("/inventory/products",
                      headers=auth).json()[0]["current_stock"] == 5
    created = client.post("/inventory/products", headers=auth, json={
        "name": "Nuevo", "sku": "NEW", "unit": "kg", "category": "meat", "country": "CO",
    })
    assert created.status_code == 201
    assert not product_cache._entries
    assert len(client.get("/inventory/products?country=CO",
               headers=auth).json()) == 2


def test_inflight_read_cannot_repopulate_after_commit():
    cache = ProductCache()
    started = Event()
    release = Event()
    writer_started = Event()

    def slow_read():
        def load():
            started.set()
            assert release.wait(5)
            return "old"
        return cache.get_or_load("product", load)

    def commit_and_invalidate():
        writer_started.set()
        with cache.lock:
            cache.clear()

    with ThreadPoolExecutor(max_workers=2) as pool:
        read = pool.submit(slow_read)
        assert started.wait(5)
        writer = pool.submit(commit_and_invalidate)
        assert writer_started.wait(5)
        release.set()
        assert read.result(timeout=5) == "old"
        writer.result(timeout=5)
    assert cache.get_or_load("product", lambda: "new") == "new"


def test_timing_header(environment):
    client, headers, _ = environment
    response = client.get("/inventory/products", headers=headers[0])
    assert response.status_code == 200
    assert float(
        response.headers["Server-Timing"].removeprefix("app;dur=")) >= 0
