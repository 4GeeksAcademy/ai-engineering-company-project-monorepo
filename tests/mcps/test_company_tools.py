from __future__ import annotations

import json
import logging
from types import SimpleNamespace

import httpx
import pytest

from mcps.company_tools.server import CompanyApi, CompanyTools, Settings, create_app


class FakeAuth:
    auth_info = None

    def bearer_auth_middleware(self, *_args, **_kwargs):
        from starlette.middleware.base import BaseHTTPMiddleware
        from starlette.responses import JSONResponse

        class RequireBearer(BaseHTTPMiddleware):
            async def dispatch(self, request, call_next):
                if not request.headers.get("authorization", "").startswith("Bearer "):
                    return JSONResponse({"detail": "missing"}, status_code=401)
                return await call_next(request)

        return RequireBearer


@pytest.fixture
def settings():
    return Settings(
        auth_issuer="https://issuer.example",
        auth_audience="healthcore-company-tools",
        resource_url="http://localhost:8765/mcp",
        api_base_url="http://api.test",
        api_token="test-api-token",
    )


def make_api(handler):
    return CompanyApi(
        "http://api.test",
        "test-api-token",
        1,
        transport=httpx.MockTransport(handler),
    )


def test_missing_bearer_token_is_rejected_before_mcp_discovery(settings):
    from starlette.testclient import TestClient

    app = create_app(settings=settings, auth=FakeAuth())
    with TestClient(app) as client:
        response = client.get("/mcp")

    assert response.status_code == 401
    assert response.json()["error_code"] == "AUTH_MISSING_TOKEN"


def test_missing_bearer_token_includes_resource_metadata_challenge(settings):
    from starlette.testclient import TestClient

    app = create_app(settings=settings, auth=FakeAuth())
    with TestClient(app) as client:
        response = client.get("/mcp")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == (
        'Bearer resource_metadata="http://localhost:8765/.well-known/oauth-protected-resource"'
    )


def test_protected_resource_metadata_lists_issuer_and_scopes(settings):
    from starlette.testclient import TestClient

    app = create_app(settings=settings, auth=FakeAuth())
    with TestClient(app) as client:
        response = client.get("/.well-known/oauth-protected-resource")

    assert response.status_code == 200
    assert response.json()["authorization_servers"] == [settings.auth_issuer]
    assert set(response.json()["scopes_supported"]) == {
        "incidents:read",
        "incidents:write",
        "inventory:read",
    }


def test_incident_create_uses_real_route_and_does_not_return_description(caplog):
    caplog.set_level(logging.INFO, logger="healthcore.mcp")
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(201, json={
            "id": 17,
            "title": "Synthetic MCP test",
            "description": "synthetic private detail",
            "category": "it_system",
            "branch": "central",
            "origin": "internal",
            "status": "open",
            "created_at": "2026-12-05T00:00:00Z",
        })

    tools = CompanyTools(make_api(handler))
    auth_info = SimpleNamespace(
        client_id="test-client", scopes=["incidents:write"])
    result = tools.manage_incident_ticket(
        auth_info,
        action="create",
        title="Synthetic MCP test",
        description="synthetic private detail",
        category="it_system",
        branch="central",
        origin="internal",
    )

    assert requests[0].method == "POST"
    assert requests[0].url.path == "/api/incident-manager/incidents"
    assert requests[0].headers["authorization"] == "Bearer test-api-token"
    assert "description" not in result
    assert result["id"] == 17
    assert "synthetic private detail" not in caplog.text
    log_entry = json.loads(caplog.records[-1].message)
    assert log_entry["client_id"] == "test-client"
    assert log_entry["tool"] == "manage_incident_ticket"
    assert log_entry["result"] == "success"


def test_incident_status_update_uses_lifecycle_endpoint():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(200, json={"id": 9, "status": "in_progress", "branch": "central"})

    tools = CompanyTools(make_api(handler))
    auth_info = SimpleNamespace(
        client_id="test-client", scopes=["incidents:write"])
    result = tools.manage_incident_ticket(
        auth_info,
        action="update",
        incident_id=9,
        status="in_progress",
    )

    assert requests[0].method == "PATCH"
    assert requests[0].url.path == "/api/incident-manager/incidents/9/status"
    assert json.loads(requests[0].content) == {"status": "in_progress"}
    assert result["status"] == "in_progress"


def test_inventory_query_filters_products_without_mutating():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(200, json=[
            {"id": 1, "name": "Masks", "sku": "MASK-1", "country": "US",
                "category": "ppe", "current_stock": 20},
            {"id": 2, "name": "Gowns", "sku": "GOWN-1",
                "country": "UK", "category": "ppe", "current_stock": 8},
        ])

    tools = CompanyTools(make_api(handler))
    auth_info = SimpleNamespace(
        client_id="test-client", scopes=["inventory:read"])
    result = tools.query_inventory(auth_info, sku="MASK-1")

    assert requests[0].method == "GET"
    assert requests[0].url.path == "/inventory/products"
    assert [product["sku"] for product in result["products"]] == ["MASK-1"]


def test_inventory_write_attempt_is_explicitly_rejected_without_api_call():
    def handler(_request):
        pytest.fail("A write attempt must not reach the inventory API")

    tools = CompanyTools(make_api(handler))
    auth_info = SimpleNamespace(
        client_id="test-client", scopes=["inventory:read"])
    result = tools.query_inventory(auth_info, action="update", product_id=3)

    assert result["error_code"] == "INVENTORY_WRITE_FORBIDDEN"


def test_inventory_read_treats_blank_optional_fields_as_unset():
    def handler(request):
        return httpx.Response(200, json=[
            {"id": 1, "name": "Masks", "sku": "MASK-1", "country": "US",
                "category": "ppe", "current_stock": 20},
            {"id": 2, "name": "Gowns", "sku": "GOWN-1", "country": "UK",
                "category": "ppe", "current_stock": 8},
        ])

    tools = CompanyTools(make_api(handler))
    auth_info = SimpleNamespace(
        client_id="test-client", scopes=["inventory:read"])
    result = tools.query_inventory(
        auth_info,
        action="",
        sku="",
        country="",
        category="",
        quantity=0,
        new_stock=0,
        operation="",
    )

    assert len(result["products"]) == 2


def test_inventory_write_fields_are_rejected_without_api_call():
    def handler(_request):
        pytest.fail("Write-oriented input must not reach the inventory API")

    tools = CompanyTools(make_api(handler))
    auth_info = SimpleNamespace(
        client_id="test-client", scopes=["inventory:read"])
    result = tools.query_inventory(auth_info, new_stock=3)

    assert result["error_code"] == "INVENTORY_WRITE_FORBIDDEN"


def test_missing_scope_is_rejected_without_calling_api():
    def handler(_request):
        pytest.fail("An unauthorized operation must not reach the API")

    tools = CompanyTools(make_api(handler))
    auth_info = SimpleNamespace(
        client_id="read-only-client", scopes=["incidents:read"])
    result = tools.manage_incident_ticket(auth_info, action="create")

    assert result["error_code"] == "AUTHORIZATION_INSUFFICIENT_SCOPE"


def test_upstream_validation_error_is_mapped_without_leaking_response_body():
    def handler(_request):
        return httpx.Response(422, json={"detail": "private validation detail"})

    api = make_api(handler)
    result = api.request("GET", "/inventory/products")

    assert result["error_code"] == "VALIDATION_ERROR"
    assert "private validation detail" not in result["message"]
