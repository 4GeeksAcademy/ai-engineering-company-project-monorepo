"""Nodos de consulta de inventario."""

import re

import asyncio
import json
import os

from services.agent.auth_context import backend_token
from services.agent.mcp_client import invoke_mcp_tool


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

    try:
        token = os.getenv("MCP_AGENT_TOKEN") or backend_token.get()

        result = asyncio.run(
            invoke_mcp_tool(
                "get_inventory",
                {"product": product},
                token,
            )
        )

        if isinstance(result, list) and result:
            if isinstance(result[0], dict) and "text" in result[0]:
                result = json.loads(result[0]["text"])
        elif isinstance(result, str):
            result = json.loads(result)

        if not isinstance(result, list):
            raise ValueError("Respuesta MCP no valida")

        return {
            "inventory_result": {
                "status": "ok" if result else "not_found",
                "products": result,
                "message": "Consulta de inventario mediante MCP.",
            }
        }

    except Exception:
        return {
            "inventory_result": {
                "status": "unavailable",
                "message": "No se pudo consultar el inventario mediante MCP.",
            }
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
