import pytest

from mcps.brasaland.permissions import (
    require_permission,
    validate_inventory_method,
    PermissionDenied,
)


def test_incident_read_allowed():
    require_permission(
        "get_incident", ["incidents:read"]
    )


def test_incident_write_denied():
    with pytest.raises(PermissionDenied):
        require_permission(
            "update_incident_status",
            ["incidents:read"]
        )


def test_incident_write_allowed():
    require_permission(
        "update_incident_status",
        ["incidents:write"]
    )


def test_inventory_read_allowed():
    require_permission(
        "get_inventory", ["inventory:read"]
    )


def test_inventory_without_scope():
    with pytest.raises(PermissionDenied):
        require_permission("get_inventory", [])


def test_inventory_get():
    validate_inventory_method("GET")


@pytest.mark.parametrize(
    "method", ["POST", "PUT", "PATCH", "DELETE"]
)
def test_inventory_write_denied(method):
    with pytest.raises(
        PermissionDenied, match="lectura"
    ):
        validate_inventory_method(method)


def test_unknown_tool_denied():
    with pytest.raises(PermissionDenied):
        require_permission("unknown", [])
