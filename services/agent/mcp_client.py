"""Cliente MCP del agente de Brasaland."""

import os

from langchain_mcp_adapters.client import (
    MultiServerMCPClient,
)


def create_mcp_client(token):
    if not token:
        raise PermissionError(
            "Se requiere un token OAuth."
        )

    url = os.getenv(
        "BRASALAND_MCP_URL",
        "http://127.0.0.1:8001/mcp",
    )

    return MultiServerMCPClient({
        "brasaland": {
            "url": url,
            "transport": "streamable_http",
            "headers": {
                "Authorization": f"Bearer {token}"
            },
        }
    })


async def invoke_mcp_tool(name, arguments, token):
    client = create_mcp_client(token)
    tools = await client.get_tools()

    for tool in tools:
        if tool.name == name:
            return await tool.ainvoke(arguments)

    raise ValueError(f"Herramienta desconocida: {name}")
