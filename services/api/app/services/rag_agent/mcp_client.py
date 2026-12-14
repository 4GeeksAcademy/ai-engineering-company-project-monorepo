"""The agent's ONLY path to Incidents Manager and Inventory data:
langchain-mcp-adapters against the remote incidents-inventory-mcp
server (mcps/incidents-inventory-mcp/), never an in-process import of
app.services.incidents/app.routers.inventory.

This module is intentionally the single choke point graph.py calls
through — docs/designs/mcp-server.md §4.3's "single active path" test
greps for any OTHER module under app/ importing app.services.incidents,
and this file is not one of them.
"""

from __future__ import annotations

import asyncio
import json
import os
import uuid
from typing import Any

from langchain_mcp_adapters.client import MultiServerMCPClient

MCP_SERVER_URL = os.environ.get("AGENT_MCP_SERVER_URL", "http://localhost:8100/mcp")
# Service-level OAuth access token (client_credentials) — O-3, still open
# per docs/designs/mcp-server.md §6: one shared token for the agent
# process, not per-end-user delegation.
_TOKEN_ENV_VAR = "AGENT_MCP_ACCESS_TOKEN"


def _client() -> MultiServerMCPClient:
    token = os.environ.get(_TOKEN_ENV_VAR, "")
    return MultiServerMCPClient(
        {
            "incidents-inventory": {
                "transport": "streamable_http",
                "url": MCP_SERVER_URL,
                "headers": {"Authorization": f"Bearer {token}"} if token else {},
            }
        }
    )


def _parse_text_payload(content: Any) -> dict[str, Any]:
    """`ToolMessage.content` is `list[ContentBlock]`; every tool here
    returns exactly one text block whose `text` is a JSON-encoded dict
    (the tool's own outcome payload, or the MCP server's rejection
    shape). Confirmed against the real server — see acall_tool()'s
    docstring."""
    if isinstance(content, list) and content and isinstance(content[0], dict) and "text" in content[0]:
        try:
            parsed = json.loads(content[0]["text"])
        except (json.JSONDecodeError, TypeError):
            return {}
        return parsed if isinstance(parsed, dict) else {}
    return {}


async def acall_tool(tool_name: str, **kwargs: Any) -> dict[str, Any]:
    """Loads the remote tools via langchain-mcp-adapters and invokes
    exactly one of them. A fresh client/session per call keeps this
    stateless and simple; the MCP server itself has no per-session
    state this agent depends on.

    Invoked as a LangGraph ToolNode would — `.ainvoke()` with a `ToolCall`
    dict, not bare kwargs — so langchain-mcp-adapters returns a real
    `ToolMessage` with `.status`, which is how it surfaces the protocol's
    `CallToolResult.is_error` flag (confirmed against a real server with
    real Keycloak auth; see docs/designs/mcp-server.md §3.6). A bare
    `.ainvoke(kwargs)` call was found, in that same pass, to return plain
    `list[ContentBlock]` on EVERY call — success included — which this
    function's previous `isinstance(result, dict)` check could never
    satisfy, silently turning every real call into outcome="error".

    On `status == "error"`, the parsed payload is the MCP server's
    rejection shape (`{"error": "invalid_input"|"insufficient_scope",
    ...}`), not a tool's own outcome vocabulary — translated here to
    `outcome="error"` so graph.py's `result["outcome"]` lookups never
    KeyError on a rejection.
    """
    client = _client()
    tools = await client.get_tools()
    by_name = {tool.name: tool for tool in tools}
    if tool_name not in by_name:
        raise RuntimeError(f"MCP server did not publish a tool named {tool_name!r}")

    tool_call = {"name": tool_name, "args": kwargs, "id": str(uuid.uuid4()), "type": "tool_call"}
    message = await by_name[tool_name].ainvoke(tool_call)
    payload = _parse_text_payload(message.content)

    if getattr(message, "status", "success") == "error":
        return {"outcome": "error", "error_message": payload.get("error") or str(message.content)}
    return payload


def call_tool(tool_name: str, **kwargs: Any) -> dict[str, Any]:
    """Sync wrapper — graph.py's nodes are synchronous today (see
    graph.py's module docstring); this is the one place that bridges
    into the async MCP call."""
    return asyncio.run(acall_tool(tool_name, **kwargs))
