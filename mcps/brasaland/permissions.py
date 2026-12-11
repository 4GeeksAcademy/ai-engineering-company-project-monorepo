"""Permisos de minimo privilegio para Brasaland MCP."""

TOOL_SCOPES = {
    "get_incident": "incidents:read",
    "create_incident": "incidents:write",
    "update_incident_status": "incidents:write",
    "get_inventory": "inventory:read",
}


class PermissionDenied(Exception):
    """Operacion no autorizada."""


def require_permission(tool_name, scopes):
    required = TOOL_SCOPES.get(tool_name)

    if required is None:
        raise PermissionDenied("FORBIDDEN_SCOPE: Operacion no permitida.")

    if required not in scopes:
        raise PermissionDenied(
            f"FORBIDDEN_SCOPE: Permiso requerido: {required}"
        )


def validate_inventory_method(method):
    if method.upper() != "GET":
        raise PermissionDenied(
            "INVENTORY_READ_ONLY: El inventario es exclusivamente de lectura."
        )
