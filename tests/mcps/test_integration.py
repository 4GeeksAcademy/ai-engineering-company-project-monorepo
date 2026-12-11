import json
import os
import httpx
import pytest
import logging

from unittest.mock import patch
from starlette.testclient import TestClient
from mcps.brasaland.app import create_app

BASE = "http://127.0.0.1:8181"


def issue_token(scope):
    if "incidents:write" in scope.split():
        client = "brasaland-ticket-manager"
        secret = "MCP_MANAGER_CLIENT_SECRET"
    else:
        client = "brasaland-agent"
        secret = "MCP_AGENT_CLIENT_SECRET"

    r = httpx.post(
        BASE + "/realms/brasaland/protocol/openid-connect/token",
        data={
            "grant_type": "client_credentials",
            "client_id": client,
            "client_secret": os.environ[secret],
            "scope": scope
        },
        timeout=15
    )
    r.raise_for_status()
    return r.json()["access_token"]


def call(token, method, product="tomate"):
    with TestClient(create_app()) as client:
        r = client.post(
            "/mcp",
            headers={
                "Authorization": "Bearer " + token,
                "Accept": "application/json, text/event-stream"
            },
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "get_inventory",
                    "arguments": {
                        "product": product,
                        "method": method
                    }
                }
            }
        )
        r.raise_for_status()

        if "text/event-stream" in r.headers.get("content-type", ""):
            return json.loads(next(
                line[6:] for line in r.text.splitlines()
                if line.startswith("data: ")
            ))

        return r.json()


def test_inventory_read(token, caplog):
    with caplog.at_level(logging.INFO):
        with patch(
            "mcps.brasaland.backend.get_inventory",
            return_value=[]
        ) as backend:
            result = call(token, "GET")
            assert backend.called
            assert "error" not in result
            assert not result["result"].get("isError")
    assert "tool=get_inventory" in caplog.text
    assert "client=" in caplog.text
    assert "result=success" in caplog.text


@pytest.mark.parametrize(
    "method", ["POST", "PUT", "PATCH", "DELETE"]
)
def test_inventory_write_blocked(token, method, caplog):
    with patch(
        "mcps.brasaland.backend.get_inventory"
    ) as backend:
        result = call(token, method)
        assert not backend.called
        assert result["result"]["isError"]
        assert "lectura" in str(result).lower()

    assert "tool=get_inventory" in caplog.text
    assert "result=PermissionDenied" in caplog.text


def test_real_incident(token):
    with TestClient(create_app()) as client:
        r = client.post(
            "/mcp",
            headers={
                "Authorization": "Bearer " + token,
                "Accept": "application/json, text/event-stream"
            },
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "get_incident",
                    "arguments": {"ticket_id": 1}
                }
            }
        )

        assert r.status_code == 200

        if "text/event-stream" in r.headers.get("content-type", ""):
            response = json.loads(next(
                line[6:] for line in r.text.splitlines()
                if line.startswith("data: ")
            ))
        else:
            response = r.json()

        assert "error" not in response
        result = response["result"]
        assert not result.get("isError"), result

        data = result.get("structuredContent")
        if data is None:
            data = json.loads(result["content"][0]["text"])

        if "result" in data:
            data = data["result"]

        assert data["id"] == 1
        print("INCIDENCIA REAL VIA MCP:", data["id"])
        print("ESTADO:", data["status"])


def test_real_inventory(token):
    response = call(token, "GET", "BRS-BEEF-001")
    assert "error" not in response

    result = response["result"]
    assert not result.get("isError"), result

    data = result.get("structuredContent")

    if data is None:
        data = json.loads(result["content"][0]["text"])

    if isinstance(data, dict):
        data = data.get("result", [data])

    assert any(
        p["sku"] == "BRS-BEEF-001"
        for p in data
    )

    print("INVENTARIO REAL VIA MCP: OK")


@pytest.fixture(scope="module")
def token():
    return issue_token("inventory:read incidents:read")


def test_real_incident_lifecycle():
    token = issue_token("incidents:read incidents:write")

    with TestClient(create_app()) as client:
        def invoke(name, args):
            r = client.post(
                "/mcp",
                headers={
                    "Authorization": "Bearer " + token,
                    "Accept": "application/json, text/event-stream"
                },
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {
                        "name": name,
                        "arguments": args
                    }
                }
            )
            r.raise_for_status()

            if "text/event-stream" in r.headers.get("content-type", ""):
                response = json.loads(next(
                    x[6:] for x in r.text.splitlines()
                    if x.startswith("data: ")
                ))
            else:
                response = r.json()

            assert "error" not in response
            result = response["result"]
            assert not result.get("isError"), result

            data = result.get("structuredContent")
            if data is None:
                data = json.loads(result["content"][0]["text"])

            return data.get("result", data)

        ticket = invoke("create_incident", {
            "title": "PRUEBA MCP AUTOMATIZADA",
            "description": "Validacion MCP",
            "category": "other",
            "origin": "internal",
            "branch": "central"
        })

        tid = ticket["id"]
        assert ticket["status"] == "open"

        for status in ["in_progress", "resolved"]:
            result = invoke("update_incident_status", {
                "ticket_id": tid,
                "status": status
            })
            assert result["status"] == status

        assert invoke("get_incident", {
            "ticket_id": tid
        })["status"] == "resolved"

        print("CICLO DE VIDA MCP OK")
