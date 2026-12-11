"""Servidor MCP de herramientas de Brasaland."""

from fastmcp import FastMCP

from services.api.incident_models import (
    IncidentCategory,
    IncidentOrigin,
    IncidentBranch,
    IncidentStatus,
)
from mcps.brasaland import backend

from mcps.brasaland.auth import audited_tool

mcp = FastMCP("Brasaland")


@mcp.tool()
def get_incident(ticket_id: int) -> dict:
    """Consulta una incidencia existente mediante su ID."""
    with audited_tool("get_incident"):
        if ticket_id <= 0:
            raise ValueError("VALIDATION_ERROR: ID de incidencia no valido")

        return backend.get_incident(ticket_id)


@mcp.tool()
def create_incident(
    title: str,
    description: str,
    category: IncidentCategory,
    origin: IncidentOrigin,
    branch: IncidentBranch,
) -> dict:
    """Crea una incidencia operativa en Brasaland."""
    with audited_tool("create_incident"):
        return backend.create_incident({
            "title": title,
            "description": description,
            "category": category,
            "origin": origin,
            "branch": branch,
        })


@mcp.tool()
def update_incident_status(
    ticket_id: int,
    status: IncidentStatus,
) -> dict:
    """Actualiza el estado de una incidencia existente."""
    with audited_tool("update_incident_status"):
        if ticket_id <= 0:
            raise ValueError("VALIDATION_ERROR: ID de incidencia no valido")

        return backend.update_incident_status(
            ticket_id, status
        )


@mcp.tool()
def get_inventory(product: str, method: str = "GET") -> list[dict]:
    """Consulta inventario por nombre o SKU. Solo lectura."""
    with audited_tool("get_inventory"):
        from mcps.brasaland.permissions import validate_inventory_method
        validate_inventory_method(method)
        if not product.strip():
            raise ValueError("VALIDATION_ERROR: Producto no valido")

        return backend.get_inventory(product)
