"""Regression for the isError protocol-flag gap found during the remote
validation pass (docs/designs/mcp-server.md §3.6): a plain dict with an
"isError" key is ordinary tool-result data to the MCP wire protocol — it
never sets the real `CallToolResult.is_error` flag that `fastmcp.Client`
and langchain-mcp-adapters actually read. Both rejection sites (auth.py's
insufficient-scope path in server.py's `_entrypoint`, and
observability.dispatch()'s invalid_input path) now return a
`fastmcp.tools.ToolResult(..., is_error=True)` instead.

This test drives the real server over a REAL HTTP socket (uvicorn in a
background thread + fastmcp.Client(transport="streamable_http")) — not
the in-memory transport the other suites use — to prove the flag survives
actual wire serialization, exactly what `isError` key alone did not do.
Token verification itself is out of scope here (that needs live Keycloak,
already exercised manually against real infra per §3.5); this test
patches server._current_auth_info() to return a crafted, already-verified
AuthInfo, and disables the bearer middleware by leaving
server._mcp_auth_singleton = None, so build_app() mounts the bare,
unwrapped FastMCP app. check_scope() and dispatch() run for real.
"""

from __future__ import annotations

import socket
import threading
import time
from contextlib import closing
from unittest.mock import AsyncMock

import pytest
import uvicorn
from fastmcp import Client
from mcpauth.types import AuthInfo

import backend_client
import observability
import server


def _free_port() -> int:
    with closing(socket.socket(socket.AF_INET, socket.SOCK_STREAM)) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _auth_info(scopes: list[str], client_id: str = "http-test-client") -> AuthInfo:
    return AuthInfo(
        token="redacted-in-test",
        issuer="https://idp.example.test",
        client_id=client_id,
        scopes=scopes,
        subject=client_id,
        claims={"sub": client_id, "scope": " ".join(scopes)},
    )


@pytest.fixture
def live_server(monkeypatch):
    """A real uvicorn server, running the real FastMCP app, over a real
    TCP socket — no bearer middleware (see module docstring)."""
    monkeypatch.setattr(server, "_mcp_auth_singleton", None)
    current_auth_info = {}
    monkeypatch.setattr(server, "_current_auth_info", lambda: current_auth_info["value"])

    port = _free_port()
    config = uvicorn.Config(server.build_app(), host="127.0.0.1", port=port, log_level="warning")
    uv_server = uvicorn.Server(config)
    thread = threading.Thread(target=uv_server.run, daemon=True)
    thread.start()
    for _ in range(100):
        if uv_server.started:
            break
        time.sleep(0.05)
    else:
        raise RuntimeError("uvicorn did not start in time")

    yield f"http://127.0.0.1:{port}/mcp", current_auth_info

    uv_server.should_exit = True
    thread.join(timeout=5)


@pytest.fixture(autouse=True)
def fresh_invocations_db():
    conn = observability._connect()
    conn.execute("DELETE FROM invocations")
    conn.commit()
    conn.close()
    yield


async def test_quantity_write_to_inventory_sets_real_protocol_error_flag(live_server, monkeypatch):
    """Valid token, valid scope (inventory:read), but a write-shaped
    `quantity` argument the tool's schema forbids. Must: set the real
    CallToolResult.is_error flag, make zero backend requests, and log
    exactly one invalid_input row."""
    url, current_auth_info = live_server
    current_auth_info["value"] = _auth_info(scopes=["inventory:read"])

    spy = AsyncMock()
    monkeypatch.setattr(backend_client.client, "request", spy)

    async with Client(url) as client:
        result = await client.call_tool("list_inventory_products", {"quantity": 5}, raise_on_error=False)

    assert result.is_error is True
    assert result.structured_content["error"] == "invalid_input"
    spy.assert_not_called()
    assert observability.count_invocations("list_inventory_products", "http-test-client", "invalid_input") == 1


async def test_insufficient_scope_over_http_sets_real_protocol_error_flag(live_server):
    """Valid token, but missing the required scope for the operation —
    the other rejection site (server.py's _entrypoint, before dispatch)."""
    url, current_auth_info = live_server
    current_auth_info["value"] = _auth_info(scopes=["incidents:read"])  # missing incidents:status

    async with Client(url) as client:
        result = await client.call_tool(
            "update_incident_status",
            {"incident_id": "BRS-000001", "status": "resolved"},
            raise_on_error=False,
        )

    assert result.is_error is True
    assert result.structured_content["error"] == "insufficient_scope"
    assert observability.count_invocations("update_incident_status", "http-test-client", "insufficient_scope") == 1


async def test_illegal_transition_over_http_preserves_reason_and_error_flag(live_server, monkeypatch):
    url, current_auth_info = live_server
    current_auth_info["value"] = _auth_info(scopes=["incidents:status"])
    from tests.test_tools_unit import _FakeResponse

    reason = "Cannot transition incident from open to resolved"
    monkeypatch.setattr(backend_client.client, "request", AsyncMock(return_value=_FakeResponse(400, {"detail": reason})))

    async with Client(url) as client:
        result = await client.call_tool(
            "update_incident_status",
            {"incident_id": "test-incident", "status": "resolved"},
            raise_on_error=False,
        )

    assert result.is_error is True
    assert result.structured_content["outcome"] == "error"
    assert result.structured_content["error_message"] == reason
    assert observability.count_invocations("update_incident_status", "http-test-client", "error") == 1


async def test_valid_listing_over_http_sets_is_error_false(live_server, monkeypatch):
    """The non-error control case: a valid, in-scope call must NOT trip
    the flag — confirms the fix didn't make every result an error."""
    url, current_auth_info = live_server
    current_auth_info["value"] = _auth_info(scopes=["inventory:read"])

    from tests.test_tools_unit import _FakeResponse

    spy = AsyncMock(return_value=_FakeResponse(200, [{"id": 1, "sku": "BRS-MED-001"}]))
    monkeypatch.setattr(backend_client.client, "request", spy)

    async with Client(url) as client:
        result = await client.call_tool("list_inventory_products", {}, raise_on_error=False)

    assert result.is_error is False
    spy.assert_awaited_once()


@pytest.mark.parametrize(
    "arguments",
    [
        {"description": "Demo incident", "category": "EQUIPMENT", "origin": "branch", "branch": "Medellin"},
        {"title": "Demo", "description": "Demo incident", "category": "INVALID", "origin": "branch", "branch": "Medellin"},
    ],
    ids=["missing-required-title", "invalid-category"],
)
async def test_invalid_create_over_http_never_calls_backend(live_server, monkeypatch, arguments):
    url, current_auth_info = live_server
    current_auth_info["value"] = _auth_info(scopes=["incidents:write"])
    spy = AsyncMock()
    monkeypatch.setattr(backend_client.client, "request", spy)

    async with Client(url) as client:
        result = await client.call_tool("create_incident", arguments, raise_on_error=False)

    assert result.is_error is True
    assert result.structured_content["error"] == "invalid_input"
    spy.assert_not_called()
    assert observability.count_invocations("create_incident", "http-test-client", "invalid_input") == 1
