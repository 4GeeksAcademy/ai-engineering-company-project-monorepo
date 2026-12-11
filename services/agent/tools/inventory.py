"""DEPRECADO: utilizar el cliente MCP del agente. Herramienta de consulta de inventario."""

import os
from services.agent.auth_context import backend_token
from typing import Literal

import httpx
from pydantic import BaseModel, Field, ValidationError

from services.schemas import IngredientResponse

TIMEOUT_SECONDS = 5.0


class InventoryRequest(BaseModel):
    product: str = Field(min_length=1)


class InventoryResult(BaseModel):
    status: Literal[
        "ok",
        "not_found",
        "timeout",
        "unauthorized",
        "unavailable",
    ]
    products: list[IngredientResponse] = Field(
        default_factory=list
    )
    message: str


def lookup_inventory(
    request: InventoryRequest,
) -> InventoryResult:

    base_url = os.getenv(
        "AGENT_BACKEND_URL",
        "http://127.0.0.1:8000",
    ).rstrip("/")

    token = backend_token.get()

    if not token:
        return InventoryResult(
            status="unauthorized",
            message="No hay credenciales de inventario.",
        )

    try:
        response = httpx.get(
            f"{base_url}/inventory/products",
            headers={
                "Authorization": f"Bearer {token}"
            },
            timeout=TIMEOUT_SECONDS,
        )

        if response.status_code in (401, 403):
            return InventoryResult(
                status="unauthorized",
                message="Acceso al inventario no autorizado.",
            )

        response.raise_for_status()

        products = [
            IngredientResponse.model_validate(item)
            for item in response.json()
        ]

        query = request.product.strip().casefold()

        matches = [
            product for product in products
            if query and (
                query in product.name.casefold()
                or query == product.sku.casefold()
            )
        ]

        if not matches:
            return InventoryResult(
                status="not_found",
                message="No se encontro el producto.",
            )

        return InventoryResult(
            status="ok",
            products=matches,
            message="Inventario recuperado correctamente.",
        )

    except httpx.TimeoutException:
        return InventoryResult(
            status="timeout",
            message="El inventario no respondio a tiempo.",
        )

    except (httpx.HTTPError, ValidationError, ValueError, TypeError):
        return InventoryResult(
            status="unavailable",
            message="No pude confirmar el stock disponible.",
        )
