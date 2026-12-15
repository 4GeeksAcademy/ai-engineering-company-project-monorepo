"""Shared outcome vocabulary and *Args contracts for every tool.

ToolOutcome is the same tool-body vocabulary already used by the
in-process agent tools this server replaces
(services/api/app/services/rag_agent/tools/contracts.py's ToolOutcome) —
kept as a plain, duplicated string enum here rather than imported, since
this is a separately deployable package (see docs/designs/mcp-server.md
§0.5 — its own uv project, no shared Python process to import from).
"""

from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ToolOutcome(str, Enum):
    FOUND = "found"
    NOT_FOUND = "not_found"
    TIMEOUT = "timeout"
    ERROR = "error"
    ACCESS_DENIED = "access_denied"


IncidentCategory = Literal["CUSTOMER_COMPLAINT", "EQUIPMENT", "SUPPLY", "FOOD_QUALITY", "STAFF"]
IncidentOrigin = Literal["customer", "branch", "headquarters"]
IncidentStatus = Literal["open", "in_progress", "resolved", "discarded"]


# ── create_incident (§1.2) — every real IncidentFields field except status,
# which this tool reserves for update_incident_status. ────────────────────
class CreateIncidentArgs(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: str = Field(..., min_length=1, description="Required. Incident title; at least 1 character.")
    description: str = Field(..., min_length=5, description="Required. Incident details; at least 5 characters.")
    category: IncidentCategory = Field(
        ...,
        description="Required. Uppercase category: CUSTOMER_COMPLAINT, EQUIPMENT, SUPPLY, FOOD_QUALITY, or STAFF.",
        examples=["EQUIPMENT"],
    )
    origin: IncidentOrigin = Field(
        ..., description="Required. Incident origin: customer, branch, or headquarters.", examples=["branch"]
    )
    branch: str = Field(..., min_length=1, description="Required. Branch name; at least 1 character.")
    customer_id: str | None = Field(
        default=None, pattern=r"^CLI-\d{6}$", description="Optional. CLI- followed by 6 digits; defaults to null.", examples=["CLI-000001"]
    )
    satisfaction_score: int | None = Field(
        default=None, ge=1, le=5, description="Optional. Integer from 1 to 5; defaults to null."
    )
    reporter_id: str | None = Field(
        default=None, pattern=r"^MGR-\d{2}$", description="Optional. MGR- followed by 2 digits; defaults to null.", examples=["MGR-01"]
    )
    incident_date: date | None = Field(
        default=None, description="Optional. Date in YYYY-MM-DD format; defaults to null.", examples=["2026-12-15"]
    )


# ── update_incident_fields (§1.3) — mirrors IncidentUpdate exactly; no
# status field at all. ─────────────────────────────────────────────────────
class UpdateIncidentFieldsArgs(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    incident_id: str
    title: str | None = Field(default=None, min_length=1)
    description: str | None = Field(default=None, min_length=5)
    category: IncidentCategory | None = None
    branch: str | None = Field(default=None, min_length=1)
    customer_id: str | None = Field(default=None, pattern=r"^CLI-\d{6}$")
    reporter_id: str | None = Field(default=None, pattern=r"^MGR-\d{2}$")


# ── update_incident_status (§1.4) — the ONLY tool that can change status.
class UpdateIncidentStatusArgs(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    incident_id: str
    status: IncidentStatus
    satisfaction_score: int | None = Field(default=None, ge=1, le=5)


# ── query_incident (§1.5) — identical field set to the existing, already-
# tested TicketQueryArgs (tools/incident_ticket.py), so question_router.py's
# tool_args construction needs no change when the transport swaps to MCP.
class QueryIncidentArgs(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    ticket_id: str | None = None
    status: IncidentStatus | None = None
    category: IncidentCategory | None = None
    branch: str | None = None
    origin: IncidentOrigin | None = None
    search: str | None = None

    @model_validator(mode="after")
    def at_least_one_criterion(self) -> "QueryIncidentArgs":
        if not any(
            [self.ticket_id, self.status, self.category, self.branch, self.origin, self.search]
        ):
            raise ValueError("At least one lookup criterion is required")
        return self


# ── list_inventory_products (§1.6) — deliberately empty: no filter/write
# field exists to accept, so any write-shaped argument (e.g. "quantity")
# is rejected by extra="forbid" before the tool body ever runs.
class ListInventoryProductsArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
