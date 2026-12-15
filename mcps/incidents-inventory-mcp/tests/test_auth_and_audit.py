"""Block 2 — MCP Auth + audit logging, testable WITHOUT a live Keycloak.

mcpauth's bearer_auth_middleware does real network-dependent JWT/JWKS
verification; that half (does a given bearer token get accepted) needs a
reachable OIDC provider and is Playground-only (see docs/designs/
mcp-server.md §3 and §6 — O-1 is still open: Keycloak-in-Codespaces is a
pending environment requirement, not something this test suite can
exercise). What IS fully testable here, with no live IdP, is everything
AFTER a token is verified: this test constructs a real mcpauth `AuthInfo`
object directly (exactly the shape the middleware would have attached to
the context var after a REAL successful verification) and drives
auth.check_scope()/observability.dispatch() with it — the same code path
production traffic runs through post-verification.
"""

from __future__ import annotations

import sqlite3
from unittest.mock import AsyncMock

import pytest
from mcpauth.types import AuthInfo

import auth
import backend_client
import observability
import server
from tools.contracts import ListInventoryProductsArgs


def _auth_info(scopes: list[str], client_id: str = "test-client") -> AuthInfo:
    return AuthInfo(
        token="redacted-in-test",
        issuer="https://idp.example.test",
        client_id=client_id,
        scopes=scopes,
        subject=client_id,
        claims={"sub": client_id, "scope": " ".join(scopes)},
    )


@pytest.fixture(autouse=True)
def fresh_invocations_db():
    conn = observability._connect()
    conn.execute("DELETE FROM invocations")
    conn.commit()
    conn.close()
    yield


def _row_count(tool: str, client_id: str, outcome: str) -> int:
    return observability.count_invocations(tool, client_id, outcome)


async def test_insufficient_scope_is_rejected_before_dispatch_and_logged_exactly_once(monkeypatch):
    good_info = _auth_info(scopes=["incidents:read"])  # missing incidents:status

    handler_spy = AsyncMock()
    monkeypatch.setitem(
        observability._TOOL_REGISTRY,
        "update_incident_status",
        (observability._TOOL_REGISTRY["update_incident_status"][0], handler_spy),
    )

    with pytest.raises(auth.InsufficientScopeError) as exc_info:
        auth.check_scope("update_incident_status", good_info)

    assert auth.insufficient_scope_response(exc_info.value) == {
        "error": "insufficient_scope",
        "required_scopes": ["incidents:status"],
    }
    handler_spy.assert_not_called()
    assert _row_count("update_incident_status", "test-client", "insufficient_scope") == 1


async def test_sufficient_scope_passes_check_and_reaches_dispatch(monkeypatch):
    good_info = _auth_info(scopes=["inventory:read"])
    auth.check_scope("list_inventory_products", good_info)  # must not raise

    spy = AsyncMock()
    monkeypatch.setattr(backend_client.client, "request", spy)
    from tests.test_tools_unit import _FakeResponse

    spy.return_value = _FakeResponse(200, [])
    result = await observability.dispatch("list_inventory_products", "test-client", **{})
    assert result["outcome"] == "not_found"  # empty catalogue, not an error
    spy.assert_awaited_once()


async def test_invalid_input_rejected_before_backend_call_logged_exactly_once(monkeypatch):
    """§2.6 extended per the sixth pass: valid scope + a write-shaped
    argument (quantity). Asserts all four things the design doc requires:
    the rejection, zero backend requests, exactly one invalid_input row,
    and (separately, in test_tools_list_schema.py) that tools/list's
    schema stays unaffected by this rejection path."""
    spy = AsyncMock()
    monkeypatch.setattr(backend_client.client, "request", spy)

    auth_info = _auth_info(scopes=["inventory:read"])
    auth.check_scope("list_inventory_products", auth_info)  # passes scope check

    result = await observability.dispatch("list_inventory_products", "test-client", quantity=5)

    # A real ToolResult(is_error=True, ...), not a plain dict with an
    # "isError" key — see observability.dispatch()'s docstring and
    # tests/test_protocol_error_flag.py for why that distinction matters
    # to the real CallToolResult.is_error wire flag.
    assert result.is_error is True
    assert result.structured_content["error"] == "invalid_input"
    spy.assert_not_called()
    assert _row_count("list_inventory_products", "test-client", "invalid_input") == 1


async def test_valid_dispatch_never_duplicates_a_log_row(monkeypatch):
    """Exactly-once guarantee: the early-rejection path (auth.check_scope)
    and the normal-dispatch path (observability.dispatch) are mutually
    exclusive for a single call — a request that reaches dispatch has, by
    construction, already passed the scope check, so it is never logged
    twice."""
    spy = AsyncMock()
    monkeypatch.setattr(backend_client.client, "request", spy)
    from tests.test_tools_unit import _FakeResponse

    spy.return_value = _FakeResponse(200, [{"id": 1, "sku": "BRS-MED-001"}])

    auth_info = _auth_info(scopes=["inventory:read"])
    auth.check_scope("list_inventory_products", auth_info)
    await observability.dispatch("list_inventory_products", "test-client")

    conn = observability._connect()
    total = conn.execute(
        "SELECT COUNT(*) FROM invocations WHERE tool = 'list_inventory_products' AND client_id = 'test-client'"
    ).fetchone()[0]
    conn.close()
    assert total == 1
