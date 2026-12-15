"""FastMCP app: registers the 5 tools (direct FunctionTool construction,
spike-verified in spike/spike_test.py) and mounts mcpauth's bearer-auth
middleware + Protected Resource Metadata route.

Run with: .venv/bin/python server.py  (reads MCP_OIDC_ISSUER,
MCP_BACKEND_BASE_URL, MCP_BACKEND_SERVICE_EMAIL/PASSWORD from the
environment — see .env.example).
"""

from __future__ import annotations

import os
from typing import Any
from urllib.parse import urlsplit

from fastmcp import FastMCP
from fastmcp.tools.function_tool import FunctionTool
from starlette.middleware import Middleware

import observability
from tools import incidents, inventory
from tools.contracts import (
    CreateIncidentArgs,
    ListInventoryProductsArgs,
    QueryIncidentArgs,
    UpdateIncidentFieldsArgs,
    UpdateIncidentStatusArgs,
)

_TOOLS: list[tuple[str, type, Any, str]] = [
    ("create_incident", CreateIncidentArgs, incidents.create_incident, "Log a new incident in the Incident Manager. Always created with status 'open' — use update_incident_status for every later lifecycle change."),
    ("update_incident_fields", UpdateIncidentFieldsArgs, incidents.update_incident_fields, "Edit an incident's title/description/category/branch/customer_id/reporter_id. Never changes status; use update_incident_status."),
    ("update_incident_status", UpdateIncidentStatusArgs, incidents.update_incident_status, "Transition an incident's lifecycle status. The ONLY tool that can change status."),
    ("query_incident", QueryIncidentArgs, incidents.query_incident, "Look up one incident by id, or search by status/category/branch/origin/free text. Read-only."),
    ("list_inventory_products", ListInventoryProductsArgs, inventory.list_inventory_products, "List every inventory product with its computed current stock. Read-only — accepts no arguments at all; any argument is rejected."),
]

for _name, _args_model, _handler, _ in _TOOLS:
    observability.register(_name, _args_model, _handler)


def _make_entrypoint(tool_name: str):
    # A closure factory, not a loop-body `def` — avoids the classic
    # late-binding bug (every closure would otherwise see the loop's
    # FINAL value of the loop variable) and keeps the registered fn's
    # signature as plain `**kwargs`, exactly what the spike verified
    # FastMCP never pre-validates against.
    async def _entrypoint(**kwargs: Any) -> dict[str, Any]:
        import auth
        from fastmcp.tools import ToolResult

        auth_info = _current_auth_info()
        try:
            auth.check_scope(tool_name, auth_info)
        except auth.InsufficientScopeError as exc:
            # A real CallToolResult.is_error, not a plain "isError" payload
            # key — see observability.dispatch()'s docstring for why that
            # distinction matters to fastmcp.Client/LangGraph.
            return ToolResult(structured_content=auth.insufficient_scope_response(exc), is_error=True)
        client_id = auth_info.client_id or auth_info.subject
        return await observability.dispatch(tool_name, client_id, **kwargs)

    return _entrypoint


def build_mcp() -> FastMCP:
    """The bare FastMCP server with all 5 tools registered — no HTTP/auth
    wrapping. Used by build_app() below and reused as-is by tests that
    exercise tools/list and tools/call via a real in-memory MCP client
    without a live OIDC provider (see tests/test_tools_list_schema.py)."""
    mcp = FastMCP("incidents-inventory-mcp")
    for name, args_model, _handler, description in _TOOLS:
        tool = FunctionTool(
            name=name,
            description=description,
            parameters=args_model.model_json_schema(),
            fn=_make_entrypoint(name),
            run_in_thread=False,
        )
        mcp.add_tool(tool)
    return mcp


def build_app():
    """Builds the FastMCP server + ASGI app with mcpauth mounted.

    check_scope() runs INSIDE each tool's dispatch closure (not via
    mcpauth's own `required_scopes`, which applies one scope list to the
    whole mounted endpoint — see auth.py's module docstring for why) —
    so every call passes through: mcpauth's middleware (JWT verification
    only) -> this per-tool scope check -> observability.dispatch().

    Real-Keycloak finding (not anticipated by the design doc): Starlette's
    `BaseHTTPMiddleware` wraps a Starlette APP's entire dispatch, not
    individual routes added to it afterward — so simply appending
    `mcp_auth.metadata_route()` to the SAME Starlette instance FastMCP's
    `http_app(middleware=[...])` returns still runs it through the bearer
    middleware, making Protected Resource Metadata itself require a
    token, defeating its own purpose (a client fetches PRM precisely to
    learn how to get a token in the first place — confirmed by actually
    curling it and getting a 401). Fixed by mounting the bearer-wrapped
    MCP app under its own path on an OUTER, unprotected Starlette app
    that also carries the metadata route — `router.lifespan_context` is
    reused so the inner app's own startup/shutdown (its session manager)
    still runs under the outer app's lifespan.
    """
    from starlette.applications import Starlette
    from starlette.middleware.base import BaseHTTPMiddleware
    from starlette.responses import JSONResponse
    from starlette.routing import Mount, Route

    mcp = build_mcp()
    mcp_auth = _mcp_auth_singleton
    inner_app = mcp.http_app(
        middleware=[Middleware(mcp_auth.bearer_auth_middleware("jwt"))] if mcp_auth else None
    )
    if mcp_auth is None:
        return inner_app

    resource = os.environ.get("MCP_RESOURCE_URL", "http://127.0.0.1:8100/mcp")
    parts = urlsplit(resource)
    metadata_path = f"/.well-known/oauth-protected-resource{parts.path}"
    metadata_url = f"{parts.scheme}://{parts.netloc}{metadata_path}"
    issuer = str(mcp_auth.server.metadata.issuer)

    async def protected_resource_metadata(_request):
        return JSONResponse({
            "resource": resource,
            "authorization_servers": [issuer],
            "bearer_methods_supported": ["header"],
        })

    async def advertise_metadata(request, call_next):
        response = await call_next(request)
        if response.status_code == 401:
            response.headers["WWW-Authenticate"] = f'Bearer resource_metadata="{metadata_url}"'
        return response

    return Starlette(
        routes=[Route(metadata_path, protected_resource_metadata), Mount("/", app=inner_app)],
        middleware=[Middleware(BaseHTTPMiddleware, dispatch=advertise_metadata)],
        lifespan=inner_app.router.lifespan_context,
    )


_mcp_auth_singleton = None


def _current_auth_info():
    """Reads the verified AuthInfo mcpauth's middleware already attached
    to the request context — see auth.py's module docstring. Tests that
    don't run through the real middleware (no live Keycloak) construct
    an AuthInfo fixture directly and call observability.dispatch()/
    auth.check_scope() themselves instead of going through this
    function (see tests/test_tools_unit.py)."""
    if _mcp_auth_singleton is None:
        raise RuntimeError("MCPAuth is not configured — call init_auth() first")
    return _mcp_auth_singleton.auth_info


def init_auth() -> None:
    global _mcp_auth_singleton
    import auth

    _mcp_auth_singleton = auth.build_mcp_auth()


if __name__ == "__main__":
    import uvicorn

    init_auth()
    uvicorn.run(build_app(), host="0.0.0.0", port=8100)
