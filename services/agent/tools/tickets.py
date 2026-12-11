"""DEPRECADO: utilizar el cliente MCP del agente. Herramienta de consulta de incidentes de Brasaland."""

import os
from typing import Literal

import httpx
from pydantic import BaseModel, Field, ValidationError

from services.api.incident_models import Incident

TIMEOUT_SECONDS = 5.0


class TicketRequest(BaseModel):
    ticket_id: int = Field(gt=0)


class TicketResult(BaseModel):
    status: Literal[
        "ok",
        "not_found",
        "timeout",
        "unavailable",
    ]
    ticket: Incident | None = None
    message: str


def lookup_ticket(request: TicketRequest) -> TicketResult:

    base_url = os.getenv(
        "AGENT_BACKEND_URL",
        "http://127.0.0.1:8000",
    ).rstrip("/")

    url = f"{base_url}/api/incidents/{request.ticket_id}"

    try:
        response = httpx.get(
            url,
            timeout=TIMEOUT_SECONDS,
        )

        if response.status_code == 404:
            return TicketResult(
                status="not_found",
                message="No se encontro el ticket solicitado.",
            )

        response.raise_for_status()

        ticket = Incident.model_validate(response.json())

        return TicketResult(
            status="ok",
            ticket=ticket,
            message="Ticket recuperado correctamente.",
        )

    except httpx.TimeoutException:
        return TicketResult(
            status="timeout",
            message="El servicio de incidentes no respondio a tiempo.",
        )

    except (httpx.HTTPError, ValidationError, ValueError):
        return TicketResult(
            status="unavailable",
            message="No pude confirmar el estado del ticket.",
        )
