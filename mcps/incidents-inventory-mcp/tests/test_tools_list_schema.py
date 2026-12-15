"""Block 1 — a REAL MCP client (fastmcp.Client, in-memory transport)
calling the real server.build_app()'s FastMCP instance, confirming
tools/list publishes exactly the fields in §1 of the design doc, and
that update_incident_status's schema is the one PATCH .../status uses
(never update_incident_fields' schema, which has no status field)."""

from __future__ import annotations

from fastmcp import Client

import server


async def test_tools_list_publishes_all_five_tools_with_real_schemas():
    mcp = server.build_mcp()
    async with Client(mcp) as client:
        tools = await client.list_tools()

    by_name = {t.name: t for t in tools}
    assert set(by_name) == {
        "create_incident",
        "update_incident_fields",
        "update_incident_status",
        "query_incident",
        "list_inventory_products",
    }

    create_schema = by_name["create_incident"].input_schema
    assert "status" not in create_schema["properties"]
    assert set(create_schema["required"]) == {"title", "description", "category", "origin", "branch"}
    properties = create_schema["properties"]
    assert properties["category"]["enum"] == ["CUSTOMER_COMPLAINT", "EQUIPMENT", "SUPPLY", "FOOD_QUALITY", "STAFF"]
    assert properties["category"]["examples"] == ["EQUIPMENT"]
    assert properties["origin"]["enum"] == ["customer", "branch", "headquarters"]
    for name in create_schema["required"]:
        assert properties[name]["description"].startswith("Required.")
    for name in {"customer_id", "satisfaction_score", "reporter_id", "incident_date"}:
        assert properties[name]["default"] is None
        assert properties[name]["description"].startswith("Optional.")

    update_fields_schema = by_name["update_incident_fields"].input_schema
    assert "status" not in update_fields_schema["properties"]

    status_schema = by_name["update_incident_status"].input_schema
    assert set(status_schema["required"]) == {"incident_id", "status"}

    inventory_schema = by_name["list_inventory_products"].input_schema
    assert inventory_schema.get("properties", {}) == {}
