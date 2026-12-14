"""Block 1 — verify the 5 tool contracts against the REAL backend
contracts, with backend_client mocked (no live backend needed).

Confirms: a valid call produces the fields tools/list actually publishes
(the same *Args model used for both), and every status change goes
through PATCH /api/v1/incidents/{id}/status, never update_incident_fields.
"""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

import backend_client
from tools import incidents, inventory
from tools.contracts import (
    CreateIncidentArgs,
    ListInventoryProductsArgs,
    QueryIncidentArgs,
    UpdateIncidentFieldsArgs,
    UpdateIncidentStatusArgs,
)


class _FakeResponse:
    def __init__(self, status_code: int, body: object) -> None:
        self.status_code = status_code
        self._body = body
        self.text = str(body)

    def json(self):
        return self._body


@pytest.fixture
def mock_backend(monkeypatch):
    spy = AsyncMock()
    monkeypatch.setattr(backend_client.client, "request", spy)
    return spy


async def test_create_incident_posts_to_incidents_and_forces_open_status(mock_backend):
    mock_backend.return_value = _FakeResponse(
        201,
        {"id": "67982737-c496-4cc3-8a79-4106458458ad", "status": "open", "title": "Walk-in fridge stopped cooling"},
    )
    args = CreateIncidentArgs(
        title="Walk-in fridge stopped cooling overnight",
        description="Compressor failure reported by closing staff",
        category="EQUIPMENT",
        origin="branch",
        branch="COL-03",
        reporter_id="MGR-07",
    )
    result = await incidents.create_incident(args)

    assert result["outcome"] == "found"
    mock_backend.assert_awaited_once()
    method, path = mock_backend.await_args.args
    assert (method, path) == ("POST", "/incidents")
    assert mock_backend.await_args.kwargs["json"]["status"] == "open"
    # CreateIncidentArgs has no status field to override this with — it is
    # unconditionally forced server-side (§1.2).
    assert "status" not in CreateIncidentArgs.model_fields


async def test_update_incident_fields_never_touches_status(mock_backend):
    mock_backend.return_value = _FakeResponse(200, {"id": "abc", "title": "renamed"})
    args = UpdateIncidentFieldsArgs(incident_id="abc", title="renamed")
    await incidents.update_incident_fields(args)

    method, path = mock_backend.await_args.args
    assert (method, path) == ("PATCH", "/incidents/abc")
    assert "status" not in mock_backend.await_args.kwargs["json"]
    assert "status" not in UpdateIncidentFieldsArgs.model_fields


async def test_update_incident_status_calls_the_status_endpoint_only(mock_backend):
    mock_backend.return_value = _FakeResponse(200, {"id": "abc", "status": "in_progress"})
    args = UpdateIncidentStatusArgs(incident_id="abc", status="in_progress")
    result = await incidents.update_incident_status(args)

    method, path = mock_backend.await_args.args
    assert (method, path) == ("PATCH", "/incidents/abc/status")
    assert result["outcome"] == "found"


async def test_update_incident_status_surfaces_illegal_transition_verbatim(mock_backend):
    mock_backend.return_value = _FakeResponse(
        400, {"detail": "Cannot transition incident from open to resolved"}
    )
    args = UpdateIncidentStatusArgs(incident_id="abc", status="resolved")
    result = await incidents.update_incident_status(args)

    assert result["outcome"] == "error"
    assert result["error_message"] == "Cannot transition incident from open to resolved"


async def test_query_incident_by_id_not_found(mock_backend):
    mock_backend.return_value = _FakeResponse(404, {"detail": "not found"})
    args = QueryIncidentArgs(ticket_id="does-not-exist")
    result = await incidents.query_incident(args)

    assert result["outcome"] == "not_found"


async def test_query_incident_requires_at_least_one_criterion():
    with pytest.raises(Exception):
        QueryIncidentArgs()


async def test_list_inventory_products_calls_the_real_endpoint_with_no_params(mock_backend):
    mock_backend.return_value = _FakeResponse(
        200,
        [{"id": 1, "sku": "BRS-MED-001", "category": "Meat", "current_stock": 12.0}],
    )
    result = await inventory.list_inventory_products(ListInventoryProductsArgs())

    assert result["outcome"] == "found"
    method, path = mock_backend.await_args.args
    assert (method, path) == ("GET", "/inventory/products")
    assert mock_backend.await_args.kwargs == {}


def test_list_inventory_products_args_has_no_fields_at_all():
    """The structural write-rejection mechanism (§1.6): there is nothing
    to validate "quantity" against because the schema has no properties."""
    schema = ListInventoryProductsArgs.model_json_schema()
    assert schema.get("properties", {}) == {}
    assert schema.get("additionalProperties") is False or "additionalProperties" not in schema
    with pytest.raises(Exception):
        ListInventoryProductsArgs(quantity=5)
