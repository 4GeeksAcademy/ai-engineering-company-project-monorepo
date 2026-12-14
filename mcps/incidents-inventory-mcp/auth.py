"""mcpauth resource-server config + per-tool scope enforcement
(docs/designs/mcp-server.md §2.1-§2.4).

Real mcpauth API (verified against the real PyPI package, mcpauth==0.1.1):
`MCPAuth(server=AuthServerConfig(...))` builds the resource server;
`mcp_auth.bearer_auth_middleware("jwt")` returns a Starlette middleware
class that verifies the bearer JWT against the configured issuer's JWKS
and stores the verified `AuthInfo` (token, issuer, client_id, scopes,
subject) in a contextvar, exposed via `mcp_auth.auth_info`.

Important finding (not in the original draft): mcpauth's
`bearer_auth_middleware(required_scopes=[...])` applies ONE fixed scope
list to every request through that middleware instance — it has no
notion of "this tool needs incidents:write, that one needs
inventory:read" within a single mounted endpoint. Since every tool in
this server shares one `tools/call` HTTP path, per-tool least-privilege
(§2.2's scope map) cannot be expressed via that parameter alone. This
module therefore uses `bearer_auth_middleware("jwt")` with NO
required_scopes (pure JWT verification + AuthInfo population only), and
enforces the per-tool scope map itself in `check_scope()` below — the
early-rejection path §2.4/§2.5 describe, now grounded in the real API's
actual capability.
"""

from __future__ import annotations

import os

from mcpauth import MCPAuth
from mcpauth.types import AuthInfo

from observability import record_invocation

# §2.2 — one scope per operation, least privilege.
REQUIRED_SCOPES: dict[str, str] = {
    "create_incident": "incidents:write",
    "update_incident_fields": "incidents:write",
    "update_incident_status": "incidents:status",
    "query_incident": "incidents:read",
    "list_inventory_products": "inventory:read",
}


class InsufficientScopeError(Exception):
    def __init__(self, tool: str, required_scope: str) -> None:
        self.tool = tool
        self.required_scope = required_scope
        super().__init__(f"{tool} requires scope {required_scope!r}")


def check_scope(tool: str, auth_info: AuthInfo) -> None:
    """Raises InsufficientScopeError (and logs exactly one
    outcome="insufficient_scope" row) if the verified token lacks the
    tool's required scope. Called BEFORE dispatch() — the tool body is
    never reached on this path (§2.4/§2.5)."""
    required = REQUIRED_SCOPES[tool]
    if required not in auth_info.scopes:
        record_invocation(tool, auth_info.client_id or auth_info.subject, outcome="insufficient_scope")
        raise InsufficientScopeError(tool, required)


def insufficient_scope_response(error: InsufficientScopeError) -> dict:
    """The 403 body shape (§2.4)."""
    return {"error": "insufficient_scope", "required_scopes": [error.required_scope]}


def build_mcp_auth() -> MCPAuth:
    """Constructed lazily (only when the server actually starts, or a
    test explicitly asks for it) — building this eagerly at import time
    would require a reachable OIDC discovery endpoint, which isn't true
    in every environment (e.g. CI, or before Keycloak is deployed per
    O-1's still-open Codespaces requirement). Uses mcpauth's own
    fetch_server_config() against the real OIDC well-known endpoint
    (MCP_OIDC_ISSUER + "/.well-known/openid-configuration"), never a
    hand-built AuthorizationServerMetadata — that real document carries
    the real jwks_uri/token_endpoint this server must trust."""
    from mcpauth.config import AuthServerType
    from mcpauth.utils import fetch_server_config

    issuer = os.environ["MCP_OIDC_ISSUER"]
    # mcpauth==0.1.1's fetch_server_config() is synchronous (backed by
    # `requests`, not httpx) despite reading like an async-friendly name —
    # confirmed by actually calling it against a running Keycloak;
    # awaiting it raises `TypeError: object AuthServerConfig can't be
    # used in 'await' expression`.
    server_config = fetch_server_config(issuer, type=AuthServerType.OIDC)
    return MCPAuth(server=server_config)
