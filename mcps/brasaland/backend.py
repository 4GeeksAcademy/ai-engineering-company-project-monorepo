"""Conexion con los servicios internos de Brasaland."""

import os

import httpx

from services.api.incident_models import (
    Incident,
    IncidentCreate,
    IncidentStatusUpdate,
)
from services.schemas import IngredientResponse
from mcps.brasaland.permissions import (
    validate_inventory_method,
)


def request_backend(method, path, token=None, payload=None):
    if path.startswith("/inventory"):
        validate_inventory_method(method)

    base_url = os.getenv(
        "AGENT_BACKEND_URL",
        "http://127.0.0.1:8000",
    ).rstrip("/")

    headers = {}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        response = httpx.request(
            method,
            f"{base_url}{path}",
            headers=headers,
            json=payload,
            timeout=5.0,
        )
    except httpx.RequestError:
        raise RuntimeError(
            "UPSTREAM_UNAVAILABLE: El backend no responde."
        ) from None

    if response.status_code == 404 and path.startswith("/api/incidents/"):
        raise ValueError(
            "TICKET_NOT_FOUND: La incidencia no existe."
        )

    if response.status_code in (400, 422):
        raise ValueError(
            "VALIDATION_ERROR: Datos no validos."
        )

    if response.status_code >= 500:
        raise RuntimeError(
            "UPSTREAM_UNAVAILABLE: Error del backend."
        )

    response.raise_for_status()
    return response.json()


def get_incident(ticket_id, token=None):
    data = request_backend(
        "GET",
        f"/api/incidents/{ticket_id}",
        token,
    )
    return Incident.model_validate(data).model_dump(mode="json")


def create_incident(payload, token=None):
    incident = IncidentCreate.model_validate(payload)

    data = request_backend(
        "POST",
        "/api/incidents",
        token,
        incident.model_dump(mode="json"),
    )
    return Incident.model_validate(data).model_dump(mode="json")


def update_incident_status(ticket_id, status, token=None):
    update = IncidentStatusUpdate(status=status)

    data = request_backend(
        "PATCH",
        f"/api/incidents/{ticket_id}/status",
        token,
        update.model_dump(mode="json"),
    )
    return Incident.model_validate(data).model_dump(mode="json")



def get_backend_token():
    username = os.environ["MCP_BACKEND_USERNAME"]
    password = os.environ["MCP_BACKEND_PASSWORD"]
    base = os.getenv(
        "AGENT_BACKEND_URL",
        "http://127.0.0.1:8000"
    ).rstrip("/")

    try:
        response = httpx.post(
            f"{base}/auth/login",
            data={
                "username": username,
                "password": password
            },
            timeout=5.0
        )
    except httpx.RequestError:
        raise RuntimeError(
            "UPSTREAM_UNAVAILABLE: El servicio de autenticacion no responde."
        ) from None

    if response.status_code >= 500:
        raise RuntimeError(
            "UPSTREAM_UNAVAILABLE: Error de autenticacion del backend."
        )
    response.raise_for_status()
    return response.json()["access_token"]


def get_inventory(product, token=None):
    token = get_backend_token()
    data = request_backend(
        "GET",
        "/inventory/products",
        token,
    )

    query = product.strip().casefold()

    products = [
        IngredientResponse.model_validate(item)
        for item in data
    ]

    return [
        item.model_dump(mode="json")
        for item in products
        if query and (
            query in item.name.casefold()
            or query == item.sku.casefold()
        )
    ]
