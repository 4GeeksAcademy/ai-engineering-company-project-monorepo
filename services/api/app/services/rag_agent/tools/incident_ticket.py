"""TicketQueryArgs — the validated argument contract question_router.py
builds for a ticket lookup.

The in-process call this contract used to drive (query_ticket(),
directly importing app.services.incidents) is retired as of the MCP
migration (docs/designs/mcp-server.md §4) — the agent now reaches
Incidents Manager only through mcp_client.py, calling the remote
`query_incident` MCP tool, whose own input schema is this exact field
set (see the design doc's §1.5). Kept here, unchanged, so
question_router.py's existing construction/validation of tool_args
needs no change.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, model_validator

from app.models.schemas import IncidentCategory, IncidentOrigin, IncidentStatus


class TicketQueryArgs(BaseModel):
    """Exactly the lookup the Incident Manager itself supports — no
    invented fields. `ticket_id` is an exact-match lookup; any of the
    filter fields are a search. At least one of the two must be given."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    ticket_id: str | None = None
    status: IncidentStatus | None = None
    category: IncidentCategory | None = None
    branch: str | None = None
    origin: IncidentOrigin | None = None
    search: str | None = None

    @model_validator(mode="after")
    def _at_least_one_criterion(self) -> "TicketQueryArgs":
        if not self.ticket_id and not any(
            [self.status, self.category, self.branch, self.origin, self.search]
        ):
            raise ValueError(
                "TicketQueryArgs requires ticket_id or at least one filter "
                "(status/category/branch/origin/search)"
            )
        return self
