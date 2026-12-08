"""Nodos de consulta de inventario."""

import re

from services.agent.tools.inventory import (
    InventoryRequest,
    lookup_inventory,
)


def extract_product(question: str):
    match = re.search(
        r"(?:stock|existencias|inventario)\s+(?:de\s+)?(.+)",
        question,
        re.IGNORECASE,
    )

    if not match:
        return None

    product = match.group(1).strip(" ¿?!.")
    return product or None


def inventory_node(state):
    product = extract_product(state["question"])

    if not product:
        return {
            "inventory_result": {
                "status": "invalid_product",
                "message": "Indica el producto que deseas consultar.",
            }
        }

    result = lookup_inventory(
        InventoryRequest(product=product)
    )

    return {
        "inventory_result": result.model_dump(mode="json")
    }


def inventory_response(state):
    products = state["inventory_result"]["products"]

    lines = [
        f"{p['name']}: {p['current_stock']} "
        f"{p['unit']} ({p['country']})"
        for p in products
    ]

    return {
        "answer": (
            "\n".join(lines)
            + "\nFuente: Inventario de Brasaland."
        )
    }


def inventory_fallback(state):
    return {
        "answer": state["inventory_result"]["message"]
    }


def route_inventory_result(state):
    if state["inventory_result"]["status"] == "ok":
        return "inventory_response"

    return "inventory_fallback"
