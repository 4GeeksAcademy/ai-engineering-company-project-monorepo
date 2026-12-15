"""Per-invocation audit logging (docs/designs/mcp-server.md §2.5).

record_invocation() is the ONLY code that writes a log row. It is called
from exactly two mutually-exclusive sites:
  1. auth.py's scope-check (outcome="insufficient_scope"), before the
     dispatch wrapper ever runs.
  2. dispatch() below, the single callable registered with FastMCP for
     every tool (via FunctionTool(..., fn=dispatch) — the spike-verified
     direct-construction pattern, since @mcp.tool()/Tool.from_function()
     reject **kwargs-shaped handlers outright).

Storage: a dedicated SQLite file under data/process/, following
services/api/app/services/rag_agent/tracing.py's own precedent (one
gitignored SQLite file per subsystem, not Supabase).
"""

from __future__ import annotations

import os
import re
import sqlite3
import time
from pathlib import Path
from typing import Any

from fastmcp.tools import ToolResult
from pydantic import ValidationError

_DB_PATH = Path(
    os.environ.get(
        "MCP_INVOCATIONS_DB_PATH",
        str(Path(__file__).resolve().parents[2] / "data" / "process" / "mcp-incidents-inventory" / "invocations.sqlite"),
    )
)

_REDACT_KEYS = re.compile(r"authorization|token|access_token|password", re.IGNORECASE)


def _redact(context: dict[str, Any]) -> dict[str, Any]:
    return {k: ("<redacted>" if _REDACT_KEYS.search(k) else v) for k, v in context.items()}


def _connect() -> sqlite3.Connection:
    _DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(_DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS invocations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tool TEXT NOT NULL,
            client_id TEXT,
            outcome TEXT NOT NULL,
            timestamp REAL NOT NULL,
            duration_ms REAL NOT NULL
        )
        """
    )
    return conn


def record_invocation(tool: str, client_id: str | None, outcome: str, **context: Any) -> None:
    """Writes exactly one row. `context` (e.g. error details) is redacted
    of anything named authorization/token/access_token/password, but is
    not currently persisted as a column — kept in the signature so call
    sites can pass extra diagnostic context without this function's
    contract changing, per §2.5."""
    _redact(context)  # defense in depth; nothing here is written today
    conn = _connect()
    try:
        conn.execute(
            "INSERT INTO invocations (tool, client_id, outcome, timestamp, duration_ms) VALUES (?, ?, ?, ?, ?)",
            (tool, client_id, outcome, time.time(), context.get("duration_ms", 0.0)),
        )
        conn.commit()
    finally:
        conn.close()


def count_invocations(tool: str, client_id: str, outcome: str) -> int:
    conn = _connect()
    try:
        cur = conn.execute(
            "SELECT COUNT(*) FROM invocations WHERE tool = ? AND client_id = ? AND outcome = ?",
            (tool, client_id, outcome),
        )
        return cur.fetchone()[0]
    finally:
        conn.close()


# ── tool-name -> (ArgsModel, handler) registry, filled by server.py ───────
_TOOL_REGISTRY: dict[str, tuple[type, Any]] = {}


def register(tool_name: str, args_model: type, handler: Any) -> None:
    _TOOL_REGISTRY[tool_name] = (args_model, handler)


async def dispatch(tool: str, client_id: str | None, **kwargs: Any) -> dict[str, Any] | ToolResult:
    """The single FastMCP-registered callable for every tool (see server.py).

    Receives the raw, unvalidated tools/call arguments. Its own pydantic
    validation runs first, inside this try/except — FastMCP never
    pre-validates, since the registered fn (this function) carries no
    type hints to infer a stricter schema from (spike-verified, §2.5).

    The invalid_input rejection returns a `ToolResult(..., is_error=True)`
    rather than a plain dict with an "isError" key: `FunctionTool.run()`'s
    `convert_result()` passes a `ToolResult` through unchanged into
    `to_mcp_result()`, which round-trips it through a real
    `CallToolResult(is_error=True, ...)` — the actual wire flag
    `fastmcp.Client`'s `result.is_error` reads. A plain dict is just
    ordinary tool-result data to the protocol; it never sets that flag
    (confirmed empirically — see docs/designs/mcp-server.md §3.6).
    """
    args_model, handler = _TOOL_REGISTRY[tool]
    start = time.monotonic()
    try:
        args = args_model.model_validate(kwargs)
    except ValidationError as exc:
        record_invocation(tool, client_id, outcome="invalid_input", duration_ms=(time.monotonic() - start) * 1000)
        return ToolResult(
            structured_content={"error": "invalid_input", "detail": exc.errors()},
            is_error=True,
        )

    result = await handler(args)
    record_invocation(
        tool, client_id, outcome=result.get("outcome", "error"), duration_ms=(time.monotonic() - start) * 1000
    )
    if tool == "update_incident_status" and result.get("outcome") == "error":
        return ToolResult(structured_content=result, is_error=True)
    return result
