"""POST /telemetry/events: per-event validation, bulk insert into telemetry_events, receipt, no auth."""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime

import pytest


def event(event_type: str = "page_viewed", **overrides) -> dict:
    base = {
        "eventId": str(uuid.uuid4()),
        "timestamp": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z",
        "sessionId": str(uuid.uuid4()),
        "userId": "anonymous",
        "event_type": event_type,
        "schemaVersion": "1.0.0",
        "requestId": str(uuid.uuid4()),
        "source": "frontend",
        "properties": {"route_template": "/inventory/products", "entry_type": "initial_load"},
    }
    return {**base, **overrides}


def test_accepts_a_batch_and_counts_it(anon_client):
    batch = [event("page_viewed"), event("form_started", properties={"form_id": "outbound_order"}), event("page_viewed")]
    response = anon_client.post("/telemetry/events", json={"events": batch})
    assert response.status_code == 200
    assert response.json() == {"received": 3, "stored": 3, "rejected": 0}


def test_accepts_the_text_plain_body_the_browser_sends(anon_client):
    # text/plain avoids the CORS preflight that makes sendBeacon fail while a page unloads.
    import json

    response = anon_client.post(
        "/telemetry/events", content=json.dumps({"events": [event()]}), headers={"Content-Type": "text/plain;charset=UTF-8"}
    )
    assert response.status_code == 200 and response.json() == {"received": 1, "stored": 1, "rejected": 0}


def test_rejects_a_body_that_is_not_json(anon_client):
    assert anon_client.post("/telemetry/events", content="not json", headers={"Content-Type": "text/plain"}).status_code == 422


def test_needs_no_token(anon_client):
    # login_failed happens before any session, and sendBeacon cannot send headers.
    assert anon_client.post("/telemetry/events", json={"events": [event("login_failed")]}).status_code == 200


def test_logs_count_and_event_types(anon_client, caplog):
    caplog.set_level(logging.INFO, logger="routes.telemetry")
    anon_client.post("/telemetry/events", json={"events": [event("page_viewed"), event("page_viewed"), event("login_failed")]})
    assert any("received=3" in r.message and "'page_viewed': 2" in r.message and "'login_failed': 1" in r.message for r in caplog.records)


def test_log_never_contains_properties(anon_client, caplog):
    caplog.set_level(logging.INFO, logger="routes.telemetry")
    anon_client.post("/telemetry/events", json={"events": [event(properties={"secret": "do-not-log-me"})]})
    assert "do-not-log-me" not in caplog.text


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"events": []},
        {"events": "nope"},
        {"events": [event()], "extra": 1},
    ],
)
def test_rejects_malformed_batches(anon_client, body):
    assert anon_client.post("/telemetry/events", json=body).status_code == 422


def test_rejects_oversized_batches(anon_client):
    assert anon_client.post("/telemetry/events", json={"events": [event() for _ in range(101)]}).status_code == 422


def test_config_exposes_the_endpoint(monkeypatch):
    import importlib

    import config

    assert config.TELEMETRY_ENDPOINT.endswith("/telemetry/events")
    monkeypatch.setenv("TELEMETRY_ENDPOINT", "https://telemetry.example/in")
    try:
        assert importlib.reload(config).TELEMETRY_ENDPOINT == "https://telemetry.example/in"
    finally:
        monkeypatch.delenv("TELEMETRY_ENDPOINT")
        importlib.reload(config)


# --- Phase 3: storage -------------------------------------------------------------------------------


def rows():
    from sqlmodel import Session, select

    import database
    from telemetry_models import TelemetryEventRow

    with Session(database.get_engine()) as session:
        return session.exec(select(TelemetryEventRow)).all()


@pytest.mark.parametrize(
    "bad",
    [
        event(eventId="not-a-uuid"),
        event(timestamp="2026-11-24 10:00:00"),
        event(event_type="PageViewed"),
        event(event_type="made_up_event"),
        event(schemaVersion="1.0"),
        event(source="mobile"),
        event(userId=""),
        event(properties="x"),
        {**event(), "email": "a@b.c"},
        {k: v for k, v in event().items() if k != "requestId"},
        "not an object",
    ],
)
def test_invalid_event_is_rejected_without_cancelling_the_batch(anon_client, bad):
    good = event()
    response = anon_client.post("/telemetry/events", json={"events": [good, bad, event()]})
    assert response.status_code == 200
    assert response.json() == {"received": 3, "stored": 2, "rejected": 1}
    assert len(rows()) == 2


def test_stores_columns_and_only_allowlisted_tags(anon_client):
    e = event(
        "page_viewed",
        source="backend",
        userId="usr_1",
        properties={"route_template": "/inventory", "entry_type": "initial_load", "secret": "do-not-store"},
    )
    anon_client.post("/telemetry/events", json={"events": [e]})
    (row,) = rows()
    assert (row.event_id, row.event_type, row.service, row.user_id, row.session_id) == (
        e["eventId"], "page_viewed", "backend", "usr_1", e["sessionId"],
    )
    assert row.timestamp.isoformat().startswith(e["timestamp"][:19])
    assert row.tags == {"route_template": "/inventory", "entry_type": "initial_load"}


def test_a_retried_event_is_stored_once(anon_client):
    e = event()
    anon_client.post("/telemetry/events", json={"events": [e]})
    response = anon_client.post("/telemetry/events", json={"events": [e, e]})
    assert response.json() == {"received": 2, "stored": 0, "rejected": 0}
    assert len(rows()) == 1


def test_a_batch_is_a_single_insert(anon_client):
    from sqlalchemy import event as sa_event

    import database

    statements = []
    engine = database.get_engine()
    sa_event.listen(engine, "before_cursor_execute", lambda c, cur, stmt, *a: statements.append(stmt))
    anon_client.post("/telemetry/events", json={"events": [event() for _ in range(20)]})
    assert len([s for s in statements if s.lstrip().upper().startswith("INSERT INTO TELEMETRY_EVENTS")]) == 1
    assert len(rows()) == 20


def test_all_invalid_batch_is_200_with_nothing_stored(anon_client):
    response = anon_client.post("/telemetry/events", json={"events": [event(eventId="x")]})
    assert response.status_code == 200 and response.json() == {"received": 1, "stored": 0, "rejected": 1}


def test_allowlists_match_the_docs():
    import json
    from pathlib import Path

    import telemetry_service

    docs = Path(__file__).resolve().parents[3] / "docs/telemetry/event-schemas.json"
    if docs.exists():
        expected = {k: frozenset(v["x-propertyAllowlist"]) for k, v in json.loads(docs.read_text())["events"].items()}
        assert telemetry_service.allowlists() == expected
