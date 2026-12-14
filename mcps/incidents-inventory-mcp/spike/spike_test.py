"""First implementation verification step (docs/designs/mcp-server.md §2.5).

Runs BEFORE any other code in mcps/incidents-inventory-mcp/ is built.
Confirms, against the pinned FastMCP version (4.1.8, see ../pyproject.toml),
using a REAL MCP client talking the real protocol (fastmcp.Client, in-memory
transport — not a bare function call) that:

1. tools/list publishes the explicitly supplied strict pydantic schema
   byte-for-byte, not something FastMCP regenerated from the handler's own
   Python signature.
2. tools/call with a payload that violates that schema still reaches the
   dispatch wrapper's own body (proven via a call counter), rather than
   being rejected by FastMCP itself before the wrapper runs.

Run with: .venv/bin/python -m pytest spike/spike_test.py -v
"""

from __future__ import annotations

import asyncio
from typing import Any

import pytest
from fastmcp import Client, FastMCP
from fastmcp.tools.function_tool import FunctionTool
from pydantic import BaseModel, ConfigDict, ValidationError


class EchoArgs(BaseModel):
    """The real, strict contract this tool's schema must reflect."""

    model_config = ConfigDict(extra="forbid")

    incident_id: str
    status: str  # intentionally not an enum here; close enough to prove the point


SCHEMA = EchoArgs.model_json_schema()

wrapper_call_count = 0
wrapper_received_args: list[dict[str, Any]] = []


async def dispatch_wrapper(**kwargs: Any) -> dict[str, Any]:
    """Stands in for observability.py's real dispatch wrapper.

    Takes raw, untyped kwargs (no type hints FastMCP could infer a stricter
    schema from) and does its OWN pydantic validation first, exactly as
    §2.5 of the design doc specifies.
    """
    global wrapper_call_count
    wrapper_call_count += 1
    wrapper_received_args.append(dict(kwargs))
    try:
        EchoArgs.model_validate(kwargs)
    except ValidationError as exc:
        return {"outcome": "invalid_input", "error_message": str(exc)}
    return {"outcome": "found", "incident": kwargs}


def build_server() -> FastMCP:
    mcp = FastMCP("spike")
    # Tool.from_function() rejects **kwargs/dict-only signatures outright
    # (ValueError: "Functions with **kwargs are not supported as tools") —
    # so the explicit-schema override must bypass from_function entirely
    # and construct the pydantic model directly, supplying `parameters`
    # (what tools/list publishes, per Tool.to_mcp_tool()) ourselves.
    tool = FunctionTool(
        name="update_incident_status",
        parameters=SCHEMA,
        fn=dispatch_wrapper,
        run_in_thread=False,
    )
    mcp.add_tool(tool)
    return mcp


@pytest.mark.asyncio
async def test_tools_list_publishes_the_explicit_strict_schema() -> None:
    mcp = build_server()
    async with Client(mcp) as client:
        tools = await client.list_tools()
    assert len(tools) == 1
    published_schema = tools[0].input_schema
    assert published_schema == SCHEMA, (
        "tools/list published a different schema than the one explicitly "
        f"supplied at registration.\nPublished: {published_schema}\nExpected: {SCHEMA}"
    )
    # Specifically: the strict contract's required fields must be visible,
    # proving this isn't the loose/empty schema dispatch_wrapper's own
    # **kwargs signature would otherwise have produced.
    assert published_schema.get("required") == ["incident_id", "status"]
    assert published_schema.get("additionalProperties") is False


@pytest.mark.asyncio
async def test_invalid_payload_still_reaches_the_wrapper() -> None:
    """The core question: does FastMCP validate-and-reject BEFORE calling
    dispatch_wrapper, or does an invalid call still enter the wrapper body
    (so the wrapper's own try/except ValidationError is what actually
    produces outcome="invalid_input")?
    """
    global wrapper_call_count, wrapper_received_args
    wrapper_call_count = 0
    wrapper_received_args = []

    mcp = build_server()
    async with Client(mcp) as client:
        # Violates EchoArgs: missing "status" entirely, and carries an
        # extra field the strict schema forbids ("quantity") — exactly
        # the §1.6 write-rejection shape from the design doc.
        result = await client.call_tool(
            "update_incident_status",
            {"incident_id": "67982737-c496-4cc3-8a79-4106458458ad", "quantity": 5},
        )

    assert wrapper_call_count == 1, (
        "dispatch_wrapper was not entered exactly once — FastMCP is validating "
        "and rejecting before dispatch, contradicting §2.5's Option B design. "
        f"call_count={wrapper_call_count}"
    )
    assert wrapper_received_args == [
        {"incident_id": "67982737-c496-4cc3-8a79-4106458458ad", "quantity": 5}
    ], "the wrapper did not receive the raw, unvalidated arguments verbatim"

    payload = result.data if hasattr(result, "data") else result
    assert payload.get("outcome") == "invalid_input", (
        "the wrapper ran but did not report invalid_input for a schema-"
        f"violating payload: {payload!r}"
    )


if __name__ == "__main__":
    import sys

    sys.exit(pytest.main([__file__, "-v"]))
