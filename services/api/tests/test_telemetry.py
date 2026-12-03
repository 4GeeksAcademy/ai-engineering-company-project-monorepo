from __future__ import annotations

from conftest import auth_headers, login, register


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


def test_telemetry_batch_returns_received_count(client):
    register(client)
    headers = auth_headers(login(client))
    response = client.post(
        "/telemetry/events",
        headers=headers,
        json={"events": [telemetry_event(), telemetry_event()]},
    )
    assert response.status_code == 200
    assert response.json() == {"received": 2}


def test_telemetry_stub_accepts_browser_batch_without_credential_headers(client):
    response = client.post("/telemetry/events",
                           json={"events": [telemetry_event()]})
    assert response.status_code == 200
    assert response.json() == {"received": 1}


def test_telemetry_rejects_extra_envelope_fields(client):
    register(client)
    headers = auth_headers(login(client))
    event = telemetry_event()
    event["password"] = "must-not-be-accepted"
    response = client.post("/telemetry/events",
                           headers=headers, json={"events": [event]})
    assert response.status_code == 422


def test_telemetry_rejects_sensitive_property_keys(client):
    register(client)
    headers = auth_headers(login(client))
    event = telemetry_event()
    event["properties"] = {"email": "person@example.com"}
    response = client.post("/telemetry/events",
                           headers=headers, json={"events": [event]})
    assert response.status_code == 422


def test_telemetry_rejects_empty_or_oversized_batch(client):
    register(client)
    headers = auth_headers(login(client))
    assert client.post("/telemetry/events", headers=headers,
                       json={"events": []}).status_code == 422

    event = telemetry_event()
    assert client.post(
        "/telemetry/events",
        headers=headers,
        json={"events": [event] * 21},
    ).status_code == 422
