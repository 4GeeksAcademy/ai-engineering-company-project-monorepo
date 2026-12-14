"""create_incident, update_incident_fields, update_incident_status,
query_incident — all backed by real HTTP calls to the deployed backend's
/api/v1/incidents endpoints (see docs/designs/mcp-server.md §1.2-§1.5).
Every status change goes through PATCH /api/v1/incidents/{id}/status —
update_incident_fields' own input schema (UpdateIncidentFieldsArgs) has
no status field, so it is structurally impossible to drive a transition
through it.
"""

from __future__ import annotations

from typing import Any

import httpx

from backend_client import BackendError, client
from tools.contracts import (
    CreateIncidentArgs,
    QueryIncidentArgs,
    ToolOutcome,
    UpdateIncidentFieldsArgs,
    UpdateIncidentStatusArgs,
)

_UNREACHABLE_MESSAGE = "The incidents service could not be reached right now"


async def create_incident(args: CreateIncidentArgs) -> dict[str, Any]:
    payload = args.model_dump(exclude_none=True)
    payload["status"] = "open"  # never caller-supplied — see §1.2
    try:
        response = await client.request("POST", "/incidents", json=payload)
    except BackendError as exc:
        kind = "timeout" if str(exc) == "timeout" else "error"
        return {"outcome": kind, "incident": None, "error_message": _UNREACHABLE_MESSAGE}

    if response.status_code == 201:
        return {"outcome": ToolOutcome.FOUND.value, "incident": response.json(), "error_message": None}
    return {"outcome": ToolOutcome.ERROR.value, "incident": None, "error_message": response.text}


async def update_incident_fields(args: UpdateIncidentFieldsArgs) -> dict[str, Any]:
    payload = args.model_dump(exclude={"incident_id"}, exclude_none=True)
    try:
        response = await client.request(
            "PATCH", f"/incidents/{args.incident_id}", json=payload
        )
    except BackendError as exc:
        kind = "timeout" if str(exc) == "timeout" else "error"
        return {"outcome": kind, "incident": None, "error_message": _UNREACHABLE_MESSAGE}

    if response.status_code == 200:
        return {"outcome": ToolOutcome.FOUND.value, "incident": response.json(), "error_message": None}
    if response.status_code == 404:
        return {"outcome": ToolOutcome.NOT_FOUND.value, "incident": None, "error_message": None}
    return {"outcome": ToolOutcome.ERROR.value, "incident": None, "error_message": response.text}


async def update_incident_status(args: UpdateIncidentStatusArgs) -> dict[str, Any]:
    payload = {"status": args.status}
    if args.satisfaction_score is not None:
        payload["satisfaction_score"] = args.satisfaction_score
    try:
        response = await client.request(
            "PATCH", f"/incidents/{args.incident_id}/status", json=payload
        )
    except BackendError as exc:
        kind = "timeout" if str(exc) == "timeout" else "error"
        return {"outcome": kind, "incident": None, "error_message": _UNREACHABLE_MESSAGE}

    if response.status_code == 200:
        return {"outcome": ToolOutcome.FOUND.value, "incident": response.json(), "error_message": None}
    if response.status_code == 404:
        return {"outcome": ToolOutcome.NOT_FOUND.value, "incident": None, "error_message": None}
    if response.status_code == 400:
        # An illegal transition — surfaced verbatim, never disguised as
        # not_found/error (§1.4).
        return {
            "outcome": ToolOutcome.ERROR.value,
            "incident": None,
            "error_message": response.json().get("detail", response.text),
        }
    return {"outcome": ToolOutcome.ERROR.value, "incident": None, "error_message": response.text}


async def query_incident(args: QueryIncidentArgs) -> dict[str, Any]:
    try:
        if args.ticket_id:
            response = await client.request("GET", f"/incidents/{args.ticket_id}")
            if response.status_code == 404:
                return {"outcome": ToolOutcome.NOT_FOUND.value, "ticket": None, "matches": None, "error_message": None}
            if response.status_code != 200:
                return {
                    "outcome": ToolOutcome.ERROR.value,
                    "ticket": None,
                    "matches": None,
                    "error_message": response.text,
                }
            return {"outcome": ToolOutcome.FOUND.value, "ticket": response.json(), "matches": None, "error_message": None}

        params = {
            k: v
            for k, v in {
                "status": args.status,
                "category": args.category,
                "branch": args.branch,
                "origin": args.origin,
                "search": args.search,
            }.items()
            if v is not None
        }
        response = await client.request("GET", "/incidents", params=params)
    except BackendError as exc:
        kind = "timeout" if str(exc) == "timeout" else "error"
        return {"outcome": kind, "ticket": None, "matches": None, "error_message": _UNREACHABLE_MESSAGE}

    if response.status_code != 200:
        return {"outcome": ToolOutcome.ERROR.value, "ticket": None, "matches": None, "error_message": response.text}
    body = response.json()
    matches = body.get("data", [])
    if not matches:
        return {"outcome": ToolOutcome.NOT_FOUND.value, "ticket": None, "matches": [], "error_message": None}
    return {"outcome": ToolOutcome.FOUND.value, "ticket": None, "matches": matches, "error_message": None}
