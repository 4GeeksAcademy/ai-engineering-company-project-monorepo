"""list_inventory_products — read-only, no filter arguments (§1.6).

GET /api/v1/inventory/products accepts no query parameters at all and
always returns the full catalogue (confirmed against
services/api/app/routers/inventory.py:list_products) — so this tool has
no filter fields to accept. Any write-shaped argument (e.g. "quantity")
is rejected by ListInventoryProductsArgs' extra="forbid" schema (empty of
fields) before the tool body ever runs; there is no code path here that
could reach an inbound/outbound order endpoint.
"""

from __future__ import annotations

from typing import Any

from backend_client import BackendError, client
from tools.contracts import ListInventoryProductsArgs, ToolOutcome


async def list_inventory_products(_args: ListInventoryProductsArgs) -> dict[str, Any]:
    try:
        response = await client.request("GET", "/inventory/products")
    except BackendError as exc:
        kind = "timeout" if str(exc) == "timeout" else "error"
        return {
            "outcome": kind,
            "products": None,
            "error_message": "The inventory service could not be reached right now",
        }

    if response.status_code != 200:
        return {"outcome": ToolOutcome.ERROR.value, "products": None, "error_message": response.text}

    products = response.json()
    if not products:
        return {"outcome": ToolOutcome.NOT_FOUND.value, "products": [], "error_message": None}
    return {"outcome": ToolOutcome.FOUND.value, "products": products, "error_message": None}
