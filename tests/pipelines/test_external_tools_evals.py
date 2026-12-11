"""Evaluaciones de enrutamiento del agente."""

from services.agent.graph import route_question
from services.agent.routing import detect_sources, rag_question


def test_ticket_routing():
    assert route_question({
        "question": "Estado del ticket 1"
    }) == "ticket_lookup"


def test_rag_routing():
    assert route_question({
        "question": "Beneficios del nivel Oro"
    }) == "retrieve"


def test_inventory_routing():
    assert route_question({
        "question": "Stock de Chimichurri"
    }) == "inventory_lookup"


def test_combined_routing():
    question = (
        "Estado del ticket 1 y beneficios del nivel Oro"
    )

    assert detect_sources(question) == ["tickets", "rag"]

    assert route_question({
        "question": question
    }) == "prepare_sources"


def test_rag_question_separation():
    question = (
        "Estado del ticket 1 y beneficios del nivel Oro"
    )

    assert rag_question(question) == "beneficios del nivel Oro"


def test_inventory_without_credentials():
    from services.agent.auth_context import backend_token
    from services.agent.tracing import run_agent

    marker = backend_token.set(None)

    try:
        trace = run_agent("Stock de Chimichurri")
        nodes = [step["node"] for step in trace["steps"]]

        assert "inventory_lookup" in nodes
        assert "inventory_fallback" in nodes
        assert "retrieve" not in nodes
        assert trace["status"] == "completed"
    finally:
        backend_token.reset(marker)


def test_combined_source_order():
    from services.agent.combined_nodes import (
        prepare_sources,
        next_source,
        collect_answer,
    )

    state = {
        "question": "Estado del ticket 1 y beneficios del nivel Oro"
    }

    state.update(prepare_sources(state))
    assert next_source(state) == "ticket_lookup"

    state["answer"] = "Respuesta de prueba"
    state.update(collect_answer(state))

    assert next_source(state) == "retrieve"


def test_ticket_timeout_fallback():
    import os
    import httpx
    from unittest.mock import patch, AsyncMock
    from services.agent.tracing import run_agent

    with patch.dict(os.environ, {"MCP_AGENT_TOKEN": "test-token"}):
        with patch(
            "services.agent.ticket_nodes.invoke_mcp_tool",
            new_callable=AsyncMock,
            side_effect=httpx.ReadTimeout("Timeout de prueba"),
        ) as mocked_mcp:
            trace = run_agent("Estado del ticket 1")

    mocked_mcp.assert_awaited_once_with(
        "get_incident",
        {"ticket_id": 1},
        "test-token",
    )

    nodes = [step["node"] for step in trace["steps"]]

    assert "ticket_lookup" in nodes
    assert "ticket_fallback" in nodes
    assert "ticket_response" not in nodes
    assert trace["status"] == "completed"


def test_real_ticket_trace():
    import json
    from pathlib import Path

    path = Path(
        "data/eval/external_tools_evidence/ticket_trace.json"
    )
    trace = json.loads(path.read_text())
    nodes = [step["node"] for step in trace["steps"]]

    assert "ticket_lookup" in nodes
    assert "ticket_response" in nodes
    assert "retrieve" not in nodes
    assert "Ticket #1" in trace["answer"]
    assert trace["status"] == "completed"


def test_real_rag_trace():
    import json
    from pathlib import Path

    path = Path(
        "data/eval/external_tools_evidence/rag_trace.json"
    )
    trace = json.loads(path.read_text())
    nodes = [step["node"] for step in trace["steps"]]

    assert "retrieve" in nodes
    assert "generate" in nodes
    assert "ticket_lookup" not in nodes
    assert "inventory_lookup" not in nodes
    assert "15%" in trace["answer"].replace(" ", "")
    assert trace["status"] == "completed"


def test_real_combined_trace():
    import json
    from pathlib import Path

    path = Path(
        "data/eval/external_tools_evidence/combined_trace.json"
    )
    trace = json.loads(path.read_text())
    nodes = [step["node"] for step in trace["steps"]]

    assert nodes.index("ticket_lookup") < nodes.index("retrieve")
    assert "combined_response" in nodes
    assert "Ticket #1" in trace["answer"]
    assert "15%" in trace["answer"].replace(" ", "")
    assert trace["status"] == "completed"
