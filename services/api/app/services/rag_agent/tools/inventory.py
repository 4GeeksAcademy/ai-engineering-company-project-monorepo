"""InventoryQueryArgs — the validated filter criteria question_router.py
builds for an inventory lookup, plus filter_products(), which applies
those criteria client-side against the MCP server's unfiltered catalog
(docs/designs/mcp-server.md §4.1/O-8).

The in-process call this contract used to drive (query_inventory(),
directly importing app.core.database/app.routers.inventory) is retired
as of the MCP migration — the agent now reaches Inventory data only
through mcp_client.py, calling the remote `list_inventory_products` MCP
tool (which, per the design doc's §1.6, takes no arguments and always
returns the full catalogue — the real `GET /api/v1/inventory/products`
endpoint has no query parameters to filter on server-side). The
filtering this tool used to do inside a SQL WHERE clause is applied
here instead, in the LangGraph adapter layer, over the full catalog
MCP returns, before any result reaches compose.py. External MCP
clients (Playground, any other agent) always receive the full,
unfiltered listing — this filtering is a LangGraph-agent-side
convenience only, never a property of the MCP tool itself.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, model_validator

MAX_SEARCH_RESULTS = 5


class InventoryQueryArgs(BaseModel):
    """Exactly the lookup the old in-process tool supported — kept
    unchanged as the filter-criteria contract for client-side filtering."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    product_id: int | None = None
    sku: str | None = None
    name: str | None = None
    category: str | None = None
    country: str | None = None
    city: str | None = None

    @model_validator(mode="after")
    def _at_least_one_criterion(self) -> "InventoryQueryArgs":
        if not any(
            [self.product_id, self.sku, self.name, self.category, self.country, self.city]
        ):
            raise ValueError(
                "InventoryQueryArgs requires product_id or at least one filter "
                "(sku/name/category/country/city)"
            )
        return self


def filter_products(products: list[dict[str, Any]], args: InventoryQueryArgs) -> dict[str, Any]:
    """Applies `args`' criteria to the MCP tool's full, unfiltered
    catalog. Returns the same `{"outcome", "product", "matches",
    "error_message"}` shape compose.py already expects — unchanged by
    this migration (§1.1's "compose.py does not need to change")."""
    if args.product_id is not None:
        match = next((p for p in products if p.get("id") == args.product_id), None)
        if match is None:
            return {"outcome": "not_found", "product": None, "matches": None, "error_message": None}
        return {"outcome": "found", "product": match, "matches": None, "error_message": None}

    def _matches(product: dict[str, Any]) -> bool:
        if args.sku and product.get("sku") != args.sku:
            return False
        if args.name and product.get("name") != args.name:
            return False
        if args.category and product.get("category") != args.category:
            return False
        if args.country and product.get("country") != args.country:
            return False
        if args.city and product.get("city") != args.city:
            return False
        return True

    matches = [p for p in products if _matches(p)][:MAX_SEARCH_RESULTS]
    if not matches:
        return {"outcome": "not_found", "product": None, "matches": None, "error_message": None}
    return {"outcome": "found", "product": None, "matches": matches, "error_message": None}
