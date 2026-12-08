"""Nodos de consulta de incidentes."""

import re

from services.agent.tools.tickets import (
    TicketRequest,
    lookup_ticket,
)


def extract_ticket_id(question: str):
    match = re.search(
        r"\b(?:tickets?|incidencias?|incidentes?)"
        r"\s*(?:n[uú]mero\s*)?#?\s*(\d+)\b",
        question,
        re.IGNORECASE,
    )

    return int(match.group(1)) if match else None


def ticket_node(state):
    ticket_id = extract_ticket_id(state["question"])

    if ticket_id is None or ticket_id <= 0:
        return {
            "ticket_result": {
                "status": "invalid_id",
                "message": "Indica un numero de ticket valido.",
            }
        }

    result = lookup_ticket(
        TicketRequest(ticket_id=ticket_id)
    )

    return {
        "ticket_result": result.model_dump(mode="json")
    }


def ticket_response(state):
    ticket = state["ticket_result"]["ticket"]

    return {
        "answer": (
            f"Ticket #{ticket['id']}\n"
            f"Estado: {ticket['status']}\n"
            f"Categoria: {ticket['category']}\n"
            f"Origen: {ticket['origin']}\n"
            f"Sucursal: {ticket['branch']}\n"
            f"Creado: {ticket['created_at']}\n"
            f"Actualizado: {ticket['updated_at']}\n"
            "Fuente: Gestor de incidentes de Brasaland."
        )
    }


def ticket_fallback(state):
    result = state["ticket_result"]

    return {
        "answer": result["message"]
    }


def route_ticket_result(state):
    if state["ticket_result"]["status"] == "ok":
        return "ticket_response"

    return "ticket_fallback"
