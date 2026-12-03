from __future__ import annotations

from collections.abc import Iterator

import database
from models import TelemetryRecord
from sqlalchemy import create_engine, event as sqlalchemy_event
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, select
from main import app
import pytest

from cache import cache_clear


@pytest.fixture
def telemetry_client(client):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)

    def get_test_db() -> Iterator[Session]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[database.get_db] = get_test_db
    yield client, engine
    app.dependency_overrides.pop(database.get_db, None)
    engine.dispose()


def telemetry_event() -> dict:
    return {
        "eventId": "550e8400-e29b-41d4-a716-446655440000",
        "timestamp": "2026-12-03T12:00:00Z",
        "sessionId": "550e8400-e29b-41d4-a716-446655440001",
        "userId": "f871e9a9-71b5-451a-aec1-0f43bb70f338",
        "event_type": "outbound_order_created",
        "schemaVersion": "1.0.0",
        "requestId": "request-telemetry-test",
        "properties": {
            "clinic_id": "clinic-us-austin-central",
            "country": "US",
            "product_id": "supply-nitrile-gloves",
            "product_category": "ppe",
            "quantity": 3,
            "department": "primary_care",
            "order_id": "order-123",
        },
    }


def test_telemetry_batch_returns_counts_and_persists_rows(telemetry_client):
    client, engine = telemetry_client
    response = client.post(
        "/telemetry/events",
        json={"events": [telemetry_event(), telemetry_event()]},
    )
    assert response.status_code == 200
    assert response.json() == {"received": 2, "stored": 2, "rejected": 0}
    with Session(engine) as session:
        rows = session.exec(select(TelemetryRecord)).all()
    assert len(rows) == 2
    assert rows[0].service == "backoffice"
    assert rows[0].event_type == "outbound_order_created"
    assert rows[0].timestamp.isoformat() == "2026-12-03T12:00:00+00:00"
    assert rows[0].tags["clinic_id"] == "clinic-us-austin-central"
    assert rows[0].value == 3


def test_telemetry_rejects_invalid_events_individually(telemetry_client):
    client, engine = telemetry_client
    invalid = telemetry_event()
    invalid["properties"] = {"email": "person@example.com"}
    response = client.post("/telemetry/events",
                           json={"events": [telemetry_event(), invalid]})
    assert response.status_code == 200
    assert response.json() == {"received": 2, "stored": 1, "rejected": 1}
    with Session(engine) as session:
        rows = session.exec(select(TelemetryRecord)).all()
    assert len(rows) == 1


def test_telemetry_maps_technical_events_and_envelope_tags(telemetry_client):
    client, engine = telemetry_client
    technical_event = telemetry_event()
    technical_event["event_type"] = "login_failed"
    technical_event["properties"] = {"reason": "invalid_credentials"}
    response = client.post(
        "/telemetry/events", json={"events": [technical_event]}
    )
    assert response.status_code == 200
    assert response.json() == {"received": 1, "stored": 1, "rejected": 0}
    with Session(engine) as session:
        row = session.exec(
            select(TelemetryRecord).where(
                TelemetryRecord.event_type == "login_failed")
        ).one()
    assert row.level == "warn"
    assert row.tags == {
        "eventId": technical_event["eventId"],
        "sessionId": technical_event["sessionId"],
        "userId": technical_event["userId"],
        "schemaVersion": technical_event["schemaVersion"],
        "requestId": technical_event["requestId"],
        "reason": "invalid_credentials",
    }


def test_telemetry_batch_uses_one_bulk_insert(telemetry_client):
    client, engine = telemetry_client
    inserts: list[str] = []

    def record_insert(_connection, _cursor, statement, _parameters, _context, _executemany):
        if statement.lstrip().upper().startswith("INSERT INTO TELEMETRY_EVENTS"):
            inserts.append(statement)

    sqlalchemy_event.listen(engine, "before_cursor_execute", record_insert)
    try:
        response = client.post(
            "/telemetry/events",
            json={"events": [telemetry_event(), telemetry_event(),
                             telemetry_event()]},
        )
    finally:
        sqlalchemy_event.remove(engine, "before_cursor_execute", record_insert)
    assert response.status_code == 200
    assert response.json() == {"received": 3, "stored": 3, "rejected": 0}
    assert len(inserts) == 1


def test_telemetry_rejects_extra_envelope_fields(telemetry_client):
    client, _engine = telemetry_client
    event = telemetry_event()
    event["password"] = "must-not-be-accepted"
    response = client.post("/telemetry/events",
                           json={"events": [event]})
    assert response.status_code == 200
    assert response.json() == {"received": 1, "stored": 0, "rejected": 1}


def test_telemetry_rejects_extra_batch_fields(telemetry_client):
    client, _engine = telemetry_client
    response = client.post("/telemetry/events",
                           json={"events": [telemetry_event()], "extra": True})
    assert response.status_code == 422


def test_telemetry_rejects_sensitive_property_keys(telemetry_client):
    client, _engine = telemetry_client
    event = telemetry_event()
    event["properties"] = {"email": "person@example.com"}
    response = client.post("/telemetry/events",
                           json={"events": [event]})
    assert response.status_code == 200
    assert response.json() == {"received": 1, "stored": 0, "rejected": 1}


def test_telemetry_report_returns_operational_metrics_and_period(telemetry_client):
    client, _engine = telemetry_client
    cache_clear()
    latency = telemetry_event()
    latency["eventId"] = "550e8400-e29b-41d4-a716-446655440010"
    latency["event_type"] = "api_latency_recorded"
    latency["properties"] = {
        "route_category": "inventory",
        "duration_ms": 125,
        "status_code": 200,
    }
    failed = telemetry_event()
    failed["eventId"] = "550e8400-e29b-41d4-a716-446655440011"
    failed["event_type"] = "login_failed"
    failed["properties"] = {"reason": "invalid_credentials"}
    assert client.post("/telemetry/events", json={"events": [latency, failed]}).status_code == 200

    response = client.get(
        "/telemetry/report",
        params={
            "start_date": "2026-12-03T00:00:00Z",
            "end_date": "2026-12-04T00:00:00Z",
        },
    )
    assert response.status_code == 200
    report = response.json()
    assert report["period"] == {
        "from": "2026-12-03T00:00:00Z",
        "to": "2026-12-04T00:00:00Z",
    }
    assert set(report["metrics"]) == {
        "events_per_day",
        "error_rate_by_type",
        "latency_by_day",
    }


def test_telemetry_report_caches_identical_period(monkeypatch, telemetry_client):
    client, _engine = telemetry_client
    cache_clear()
    calls = {"count": 0}

    import routes.telemetry as telemetry_routes

    original = telemetry_routes._build_telemetry_report

    def counted(session, start_date, end_date):
        calls["count"] += 1
        return original(session, start_date, end_date)

    monkeypatch.setattr(telemetry_routes, "_build_telemetry_report", counted)
    params = {
        "start_date": "2026-12-03T00:00:00Z",
        "end_date": "2026-12-04T00:00:00Z",
    }
    assert client.get("/telemetry/report", params=params).status_code == 200
    assert client.get("/telemetry/report", params=params).status_code == 200
    assert calls["count"] == 1


def test_telemetry_report_rejects_invalid_period(telemetry_client):
    client, _engine = telemetry_client
    response = client.get(
        "/telemetry/report",
        params={
            "start_date": "2026-12-04T00:00:00Z",
            "end_date": "2026-12-03T00:00:00Z",
        },
    )
    assert response.status_code == 422


def test_telemetry_rejects_empty_or_oversized_batch(telemetry_client):
    client, _engine = telemetry_client
    assert client.post("/telemetry/events",
                       json={"events": []}).status_code == 422

    event = telemetry_event()
    assert client.post(
        "/telemetry/events",
        json={"events": [event] * 21},
    ).status_code == 422
