from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest


spec = importlib.util.spec_from_file_location("mcp_demo", Path(__file__).parents[1] / "mcp-demo.py")
assert spec and spec.loader
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)

PUBLIC_URL = "https://demo-8100.app.github.dev/mcp"


def tool(name, schema=None):
    return SimpleNamespace(name=name, input_schema=schema or {})


def test_schema_checks_required_fields_and_category_enum():
    schema = {
        "required": ["title", "description", "category", "origin", "branch"],
        "properties": {
            "title": {}, "description": {}, "origin": {}, "branch": {},
            "category": {"type": "string", "enum": ["CUSTOMER_COMPLAINT", "EQUIPMENT", "SUPPLY", "FOOD_QUALITY", "STAFF"]},
        },
    }
    assert demo.verify_schema([tool("create_incident", schema)])[0]
    schema["properties"]["category"]["enum"].remove("STAFF")
    assert not demo.verify_schema([tool("create_incident", schema)])[0]
    schema["required"].remove("title")
    assert not demo.verify_schema([tool("create_incident", schema)])[0]


@pytest.mark.asyncio
@pytest.mark.parametrize("challenge,metadata_status,metadata,expected", [
    ("", 200, {}, False),
    ('Bearer resource_metadata="https://demo-8100.app.github.dev/.well-known/oauth-protected-resource"',
     200, {"resource": PUBLIC_URL, "authorization_servers": ["https://idp.example"]}, True),
    ('Bearer resource_metadata="https://other.example/metadata"', 200, {}, False),
    ('Bearer resource_metadata="https://demo-8100.app.github.dev/.well-known/oauth-protected-resource"',
     401, {}, False),
])
async def test_challenge_follows_only_public_origin(monkeypatch, challenge, metadata_status, metadata, expected):
    requests = []

    def handler(request):
        requests.append(request)
        if request.method == "POST":
            return httpx.Response(401, headers={"WWW-Authenticate": challenge})
        return httpx.Response(metadata_status, json=metadata)

    async_client = httpx.AsyncClient
    monkeypatch.setattr(demo.httpx, "AsyncClient", lambda **kwargs: async_client(
        transport=httpx.MockTransport(handler), **kwargs
    ))
    report = demo.AcceptanceReport()
    await demo.check_challenge(PUBLIC_URL, report)
    assert report.rows[0][3]
    assert report.rows[1][3] is expected
    assert len(requests) == (2 if "demo-8100" in challenge else 1)


@pytest.mark.asyncio
@pytest.mark.parametrize("transition_is_error", [True, False])
async def test_public_matrix_runs_all_tools_and_reuses_incident(monkeypatch, transition_is_error):
    incident_id = "67982737-c496-4cc3-8a79-4106458458ad"
    calls = []

    class FakeClient:
        def __init__(self, url, auth, timeout):
            self.auth = auth

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def list_tools(self):
            schema = {
                "required": ["title", "description", "category", "origin", "branch"],
                "properties": {
                    "title": {}, "description": {}, "origin": {}, "branch": {},
                    "category": {"type": "string", "enum": ["CUSTOMER_COMPLAINT", "EQUIPMENT", "SUPPLY", "FOOD_QUALITY", "STAFF"]},
                },
            }
            return [tool(name, schema if name == "create_incident" else None) for name in (
                "create_incident", "query_incident", "update_incident_fields",
                "update_incident_status", "list_inventory_products",
            )]

        async def call_tool(self, name, args, raise_on_error):
            calls.append((self.auth, name, args))
            if self.auth == "readonly":
                return SimpleNamespace(is_error=True, structured_content={"error": "insufficient_scope", "required_scopes": ["incidents:status"]})
            if name == "create_incident":
                self.title = args["title"]
                data = {"outcome": "found", "incident": {"id": incident_id, "status": "open", "title": self.title}}
            elif name == "query_incident":
                data = {"outcome": "found", "ticket": {"id": incident_id, "status": "open", "title": self.title}}
            elif name == "update_incident_fields":
                data = {"outcome": "found", "incident": {"id": incident_id, "title": args["title"]}}
            elif name == "update_incident_status" and args["status"] == "resolved":
                return SimpleNamespace(is_error=transition_is_error, structured_content={
                    "outcome": "error", "error_message": "Cannot transition incident from open to resolved",
                })
            elif name == "update_incident_status":
                data = {"outcome": "found", "incident": {"id": incident_id, "status": "in_progress"}}
            elif args:
                return SimpleNamespace(is_error=True, structured_content={
                    "error": "invalid_input", "detail": [{"loc": ["quantity"]}],
                })
            else:
                data = {"outcome": "found", "products": [{"id": 1}]}
            return SimpleNamespace(is_error=False, structured_content=data)

    monkeypatch.setattr(demo, "Client", FakeClient)
    report = demo.AcceptanceReport()
    await demo.check_public_tools(PUBLIC_URL, "full", "readonly", report)
    assert len(report.rows) == len(demo.ACCEPTANCE_CASES)
    failures = [row[0] for row in report.rows if not row[3]]
    assert failures == ([] if transition_is_error else ["Transición ilegal"])
    assert len([call for call in calls if call[1] == "create_incident"]) == 1
    assert all(args.get("ticket_id", args.get("incident_id")) == incident_id
               for _, name, args in calls if name in {"query_incident", "update_incident_fields", "update_incident_status"})


@pytest.mark.asyncio
async def test_missing_tokens_marks_every_tool_case_failed(monkeypatch):
    async def skip(*args):
        pass

    def fail_token(*args):
        raise demo.DemoError("failed")

    monkeypatch.setattr(demo, "check_challenge", skip)
    monkeypatch.setattr(demo, "check_invalid_token", skip)
    monkeypatch.setattr(demo, "token", fail_token)
    report = demo.AcceptanceReport()
    await demo.check_public(PUBLIC_URL, {}, report)
    assert len(report.rows) == len(demo.ACCEPTANCE_CASES) + 1
    assert not any(row[3] for row in report.rows)


@pytest.mark.asyncio
async def test_connection_failure_does_not_print_exception_contents(monkeypatch, capsys):
    class BrokenClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            raise RuntimeError("sensitive exception contents")

        async def __aexit__(self, *args):
            pass

    monkeypatch.setattr(demo, "Client", BrokenClient)
    report = demo.AcceptanceReport()
    await demo.check_public_tools(PUBLIC_URL, "secret-full", "secret-readonly", report)
    assert not report.print()
    output = capsys.readouterr().out
    assert "secret" not in output
    assert "sensitive exception contents" not in output
    assert len(report.rows) == len(demo.ACCEPTANCE_CASES)
