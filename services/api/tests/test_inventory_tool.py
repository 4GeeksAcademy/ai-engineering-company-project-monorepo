"""Unit tests for filter_products() (app/services/rag_agent/tools/
inventory.py) — the LangGraph-side filtering applied to
list_inventory_products' unfiltered catalog (docs/designs/
mcp-server.md §4.1/O-8). The MCP tool itself (the real GET
/api/v1/inventory/products call, and its write-rejection behavior) is
tested at the source, in mcps/incidents-inventory-mcp/tests/ — this file
only exercises the plain-dict filtering logic, no DB, no HTTP.
"""

from __future__ import annotations

import pytest

from app.services.rag_agent.tools.inventory import InventoryQueryArgs, filter_products

_CATALOG = [
    {"id": 1, "sku": "BRS-MED-001", "name": "Churrasco", "category": "Meat", "country": "Colombia", "city": "Medellín", "current_stock": 12.0, "minimum_stock": 5.0},
    {"id": 2, "sku": "BRS-BOG-001", "name": "Arepa", "category": "Other", "country": "Colombia", "city": "Bogotá", "current_stock": 0.0, "minimum_stock": 5.0},
]


def test_filter_by_product_id_matches_exactly_one_product():
    result = filter_products(_CATALOG, InventoryQueryArgs(product_id=1))
    assert result["outcome"] == "found"
    assert result["product"]["sku"] == "BRS-MED-001"
    assert result["matches"] is None


def test_filter_by_product_id_not_in_catalog_is_not_found():
    result = filter_products(_CATALOG, InventoryQueryArgs(product_id=999))
    assert result["outcome"] == "not_found"


def test_filter_by_sku_matches_one_product_and_excludes_the_other():
    result = filter_products(_CATALOG, InventoryQueryArgs(sku="BRS-MED-001"))
    assert result["outcome"] == "found"
    skus = [m["sku"] for m in result["matches"]]
    assert skus == ["BRS-MED-001"]
    assert "BRS-BOG-001" not in skus


def test_filter_by_category_excludes_non_matching_products():
    result = filter_products(_CATALOG, InventoryQueryArgs(category="Meat"))
    assert result["outcome"] == "found"
    assert [m["sku"] for m in result["matches"]] == ["BRS-MED-001"]


def test_filter_with_no_matching_criterion_is_not_found():
    result = filter_products(_CATALOG, InventoryQueryArgs(sku="DOES-NOT-EXIST"))
    assert result["outcome"] == "not_found"


def test_args_require_at_least_one_criterion():
    with pytest.raises(Exception):
        InventoryQueryArgs()
