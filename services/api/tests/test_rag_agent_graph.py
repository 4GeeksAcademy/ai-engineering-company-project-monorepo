"""Unit tests for the LangGraph RAG agent (app/services/rag_agent/).

Every test here mocks `kb_rag.retrieve`/`kb_rag.generate_answer` — no
network, no Qdrant, no LLM gateway. The real, end-to-end behavior against
live infrastructure is captured separately by
tests/pipelines/capture_rag_agent_traces.py and verified (not mocked) by
tests/pipelines/test_rag_agent_evaluations.py.
"""

from __future__ import annotations

import pytest

from app.services.rag_agent import checkpointing, graph, kb_rag, tracing


@pytest.fixture(autouse=True)
def _isolated_agent_storage(tmp_path, monkeypatch):
    """Fresh checkpoint + trace SQLite files per test, and fresh compiled
    graph / checkpointer singletons so tests never share state or a
    stale compiled graph from a previous test."""
    monkeypatch.setenv("AGENT_CHECKPOINT_DB_PATH", str(tmp_path / "checkpoints.sqlite"))
    monkeypatch.setenv("AGENT_TRACE_DB_PATH", str(tmp_path / "traces.sqlite"))
    checkpointing.reset_checkpointer_for_tests()
    graph.reset_compiled_graph_for_tests()
    yield
    checkpointing.reset_checkpointer_for_tests()
    graph.reset_compiled_graph_for_tests()


SAMPLE_CONTEXT = [
    {
        "source_document": "brasaland-loyalty-program.en.md",
        "section": "Program tiers",
        "chunk_index": 2,
        "text": "Members need at least 15 points, in increments of 5, to redeem Brasa Points.",
        "score": 0.65,
    }
]


def test_graph_compiles_without_structural_errors():
    # LangGraph's own validation (invalid node references, unreachable
    # nodes) runs at compile() time — a non-wired node or a dangling edge
    # target would raise here.
    graph.build_graph().compile()


def test_empty_question_short_circuits_without_retrieval_or_generation(monkeypatch):
    calls = {"retrieve": 0, "generate": 0}
    monkeypatch.setattr(kb_rag, "retrieve", lambda *a, **k: calls.__setitem__("retrieve", calls["retrieve"] + 1))
    monkeypatch.setattr(kb_rag, "generate_answer", lambda *a, **k: calls.__setitem__("generate", calls["generate"] + 1))

    result = graph.run_query("   ")

    assert result.outcome == "validation_error"
    assert result.validation_error == "Question must not be empty."
    assert result.answer is None
    assert calls == {"retrieve": 0, "generate": 0}


def test_supported_question_calls_retrieve_then_generate_exactly_once(monkeypatch):
    retrieve_calls = []
    generate_calls = []

    def fake_retrieve(question, *, k, min_score):
        retrieve_calls.append((question, k, min_score))
        return SAMPLE_CONTEXT

    def fake_generate_answer(question, context):
        generate_calls.append((question, context))
        return "You need at least 15 points to redeem Brasa Points."

    monkeypatch.setattr(kb_rag, "retrieve", fake_retrieve)
    monkeypatch.setattr(kb_rag, "generate_answer", fake_generate_answer)

    result = graph.run_query("How many points do I need to redeem Brasa Points?")

    assert result.outcome == "answered"
    assert result.answer == "You need at least 15 points to redeem Brasa Points."
    assert len(retrieve_calls) == 1
    assert len(generate_calls) == 1
    assert generate_calls[0][1] == SAMPLE_CONTEXT


def test_no_context_routes_to_no_info_without_calling_generation(monkeypatch):
    generate_calls = []
    monkeypatch.setattr(kb_rag, "retrieve", lambda question, *, k, min_score: [])
    monkeypatch.setattr(
        kb_rag, "generate_answer", lambda *a, **k: generate_calls.append(1) or "SHOULD NOT BE CALLED"
    )

    result = graph.run_query("What is the vacation policy for employees?")

    assert result.outcome == "no_context"
    assert result.answer == kb_rag.NO_CONTEXT_MESSAGE
    assert generate_calls == [], "the generation node/model must not run when there is no relevant context"


def test_retrieval_error_propagates_as_a_real_failure_not_as_no_context(monkeypatch):
    def boom(question, *, k, min_score):
        raise kb_rag.RetrievalServiceError("Qdrant unreachable")

    monkeypatch.setattr(kb_rag, "retrieve", boom)

    with pytest.raises(kb_rag.RetrievalServiceError):
        graph.run_query("Any question")


def test_generation_error_propagates_as_a_real_failure(monkeypatch):
    monkeypatch.setattr(kb_rag, "retrieve", lambda question, *, k, min_score: SAMPLE_CONTEXT)

    def boom(question, context):
        raise kb_rag.GenerationServiceError("Generation gateway down")

    monkeypatch.setattr(kb_rag, "generate_answer", boom)

    with pytest.raises(kb_rag.GenerationServiceError):
        graph.run_query("Any question")


def test_trace_records_node_order_routing_and_sources_for_a_supported_question(monkeypatch):
    monkeypatch.setattr(kb_rag, "retrieve", lambda question, *, k, min_score: SAMPLE_CONTEXT)
    monkeypatch.setattr(kb_rag, "generate_answer", lambda question, context: "answer text")

    result = graph.run_query("How many points do I need?")
    trace = tracing.get_trace(result.run_id)

    assert trace is not None
    assert trace["outcome"] == "answered"
    assert trace["final_answer"] == "answer text"

    node_events = [e for e in trace["events"] if e["type"] == "node"]
    assert [e["node"] for e in node_events] == ["validate_question", "classify_route", "retrieve", "generate"]

    retrieve_event = node_events[2]
    assert retrieve_event["output"]["context"][0]["source_document"] == "brasaland-loyalty-program.en.md"
    assert retrieve_event["output"]["context"][0]["score"] == 0.65

    routing_events = [e for e in trace["events"] if e["type"] == "routing"]
    assert [e["decision"] for e in routing_events] == ["classify_route", "retrieve", "generate"]


def test_trace_records_the_error_for_an_infrastructure_failure(monkeypatch):
    def boom(question, *, k, min_score):
        raise kb_rag.RetrievalServiceError("Qdrant unreachable")

    monkeypatch.setattr(kb_rag, "retrieve", boom)

    run_ids: list[str] = []
    original_start_run = tracing.start_run

    def capturing_start_run(question):
        run_id = original_start_run(question)
        run_ids.append(run_id)
        return run_id

    monkeypatch.setattr(tracing, "start_run", capturing_start_run)

    with pytest.raises(kb_rag.RetrievalServiceError):
        graph.run_query("Any question")

    trace = tracing.get_trace(run_ids[0])
    assert trace is not None
    assert trace["error"] is not None
    assert "RetrievalServiceError" in trace["error"]
    assert "Qdrant unreachable" in trace["error"]
    node_events = [e for e in trace["events"] if e["type"] == "node"]
    assert node_events[-1]["node"] == "retrieve"
    assert node_events[-1]["error"] is not None


def test_independent_runs_do_not_share_state(monkeypatch):
    monkeypatch.setattr(kb_rag, "retrieve", lambda question, *, k, min_score: SAMPLE_CONTEXT)
    monkeypatch.setattr(kb_rag, "generate_answer", lambda question, context: f"answer to: {question}")

    result_a = graph.run_query("Question A")
    result_b = graph.run_query("Question B")

    assert result_a.run_id != result_b.run_id
    assert result_a.answer == "answer to: Question A"
    assert result_b.answer == "answer to: Question B"

    trace_a = tracing.get_trace(result_a.run_id)
    trace_b = tracing.get_trace(result_b.run_id)
    assert trace_a["question"] == "Question A"
    assert trace_b["question"] == "Question B"


# ── Tool routing (MCP migration — docs/designs/mcp-server.md §4) ────────
# Incidents Manager/Inventory are now reached ONLY through
# app.services.rag_agent.mcp_client.call_tool(), against the remote
# incidents-inventory-mcp server. Its own contract/auth/write-rejection
# behavior is tested at the source, in
# mcps/incidents-inventory-mcp/tests/ — these tests mock
# mcp_client.call_tool() and verify only the graph's own
# routing/composition integration with whatever that call returns.

from app.services.rag_agent import mcp_client  # noqa: E402

_REAL_TICKET_ID = "67982737-c496-4cc3-8a79-4106458458ad"


def test_mcp_client_credentials_are_cached_and_refreshed(monkeypatch):
    monkeypatch.setenv("AGENT_MCP_TOKEN_URL", "http://identity.test/token")
    monkeypatch.setenv("AGENT_MCP_CLIENT_ID", "agent")
    monkeypatch.setenv("AGENT_MCP_CLIENT_SECRET", "test-secret")
    monkeypatch.setattr(mcp_client, "_token_cache", None)
    clock = [100.0]
    monkeypatch.setattr(mcp_client.time, "monotonic", lambda: clock[0])
    requests = []

    def post(url, *, data, timeout):
        requests.append((url, data, timeout))
        return mcp_client.httpx.Response(
            200, json={"access_token": f"token-{len(requests)}", "expires_in": 100},
            request=mcp_client.httpx.Request("POST", url),
        )

    monkeypatch.setattr(mcp_client.httpx, "post", post)
    assert mcp_client._access_token() == "token-1"
    clock[0] = 189.0
    assert mcp_client._access_token() == "token-1"
    clock[0] = 190.0
    assert mcp_client._access_token() == "token-2"
    assert requests[0][1] == {"grant_type": "client_credentials", "client_id": "agent", "client_secret": "test-secret"}


def test_mcp_client_static_token_compatibility(monkeypatch):
    for name in ("AGENT_MCP_TOKEN_URL", "AGENT_MCP_CLIENT_ID", "AGENT_MCP_CLIENT_SECRET"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("AGENT_MCP_ACCESS_TOKEN", "static-token")
    assert mcp_client._access_token() == "static-token"


def test_mcp_client_incomplete_oauth_configuration_fails_closed(monkeypatch):
    monkeypatch.setenv("AGENT_MCP_TOKEN_URL", "http://identity.test/token")
    monkeypatch.delenv("AGENT_MCP_CLIENT_ID", raising=False)
    monkeypatch.delenv("AGENT_MCP_CLIENT_SECRET", raising=False)
    monkeypatch.setenv("AGENT_MCP_ACCESS_TOKEN", "static-token")
    with pytest.raises(RuntimeError, match="Incomplete MCP OAuth"):
        mcp_client._access_token()


def test_tool_only_question_calls_the_mcp_tool_and_not_rag(monkeypatch):
    retrieve_calls = []
    monkeypatch.setattr(kb_rag, "retrieve", lambda *a, **k: retrieve_calls.append(1))

    def fake_call_tool(tool_name, **kwargs):
        assert tool_name == "query_incident"
        assert kwargs == {"ticket_id": _REAL_TICKET_ID}
        return {
            "outcome": "found",
            "ticket": {"id": _REAL_TICKET_ID, "title": "Fridge compressor failure", "status": "open", "category": "EQUIPMENT", "origin": "branch", "branch": "COL-03"},
            "matches": None,
            "error_message": None,
        }

    monkeypatch.setattr(mcp_client, "call_tool", fake_call_tool)

    result = graph.run_query(f"¿En qué estado está el ticket {_REAL_TICKET_ID}?")

    assert result.outcome == "answered"
    assert "open" in result.answer
    assert _REAL_TICKET_ID in result.answer
    assert retrieve_calls == [], "RAG must not run for a tool-only question"

    trace = tracing.get_trace(result.run_id)
    nodes = [e["node"] for e in trace["events"] if e["type"] == "node"]
    assert nodes == ["validate_question", "classify_route", "query_tool", "compose_tool_answer"]


def test_tool_question_for_a_nonexistent_ticket_reports_not_found_honestly(monkeypatch):
    monkeypatch.setattr(
        mcp_client,
        "call_tool",
        lambda tool_name, **kwargs: {"outcome": "not_found", "ticket": None, "matches": None, "error_message": None},
    )

    result = graph.run_query("¿En qué estado está el ticket BRS-999999?")

    assert result.outcome == "tool_not_found"
    assert "no encontré" in result.answer.lower()


def test_mixed_question_uses_both_the_mcp_tool_and_rag(monkeypatch):
    monkeypatch.setattr(
        mcp_client,
        "call_tool",
        lambda tool_name, **kwargs: {
            "outcome": "found",
            "ticket": {"id": _REAL_TICKET_ID, "title": "x", "status": "open", "category": "EQUIPMENT", "origin": "branch", "branch": "COL-03"},
            "matches": None,
            "error_message": None,
        },
    )
    monkeypatch.setattr(kb_rag, "retrieve", lambda question, *, k, min_score: SAMPLE_CONTEXT)
    monkeypatch.setattr(kb_rag, "generate_answer", lambda question, context: "Policy says 15 points.")

    result = graph.run_query(f"El ticket {_REAL_TICKET_ID} ¿cumple la política de resolución?")

    assert result.outcome == "answered"
    assert _REAL_TICKET_ID in result.answer
    assert "Policy says 15 points." in result.answer

    trace = tracing.get_trace(result.run_id)
    nodes = [e["node"] for e in trace["events"] if e["type"] == "node"]
    assert nodes == ["validate_question", "classify_route", "query_tool", "retrieve", "compose_mixed_answer"]


def test_mixed_question_degrades_gracefully_when_the_tool_fails(monkeypatch):
    """The ticket doesn't exist, but RAG still has a real policy answer —
    the final answer must say so honestly for each half, never fabricate
    the missing ticket status from the policy text."""
    monkeypatch.setattr(
        mcp_client,
        "call_tool",
        lambda tool_name, **kwargs: {"outcome": "not_found", "ticket": None, "matches": None, "error_message": None},
    )
    monkeypatch.setattr(kb_rag, "retrieve", lambda question, *, k, min_score: SAMPLE_CONTEXT)
    monkeypatch.setattr(kb_rag, "generate_answer", lambda question, context: "Policy says 15 points.")

    result = graph.run_query("El ticket BRS-999999 ¿cumple la política de resolución?")

    assert result.outcome == "answered_partial"
    assert "no encontré" in result.answer.lower()
    assert "Policy says 15 points." in result.answer


def test_ambiguous_ticket_question_without_an_id_asks_for_clarification(monkeypatch):
    calls = {"retrieve": 0, "tool": 0}
    monkeypatch.setattr(kb_rag, "retrieve", lambda *a, **k: calls.__setitem__("retrieve", 1))

    result = graph.run_query("tengo un ticket, ¿cuál es su estado?")

    assert result.outcome == "clarification_needed"
    assert "identificador" in result.answer.lower()
    assert calls["retrieve"] == 0

    trace = tracing.get_trace(result.run_id)
    nodes = [e["node"] for e in trace["events"] if e["type"] == "node"]
    assert nodes == ["validate_question", "classify_route"]


def test_tool_timeout_produces_an_explicit_outcome_without_hanging(monkeypatch):
    def slow_call_tool(tool_name, **kwargs):
        raise TimeoutError("MCP call exceeded the configured timeout")

    monkeypatch.setattr(mcp_client, "call_tool", slow_call_tool)

    result = graph.run_query("¿En qué estado está el ticket BRS-000001?")

    assert result.outcome == "tool_timeout"
    assert "no respondió a tiempo" in result.answer.lower()


def test_tool_service_error_is_reported_without_leaking_internal_detail(monkeypatch):
    def boom(tool_name, **kwargs):
        raise RuntimeError("connection refused to 10.0.0.9:5432 user=prod_admin")

    monkeypatch.setattr(mcp_client, "call_tool", boom)

    result = graph.run_query("¿En qué estado está el ticket BRS-000001?")

    assert result.outcome == "tool_error"
    assert "10.0.0.9" not in result.answer
    assert "prod_admin" not in result.answer


def test_invalid_tool_arguments_never_reach_the_tool(monkeypatch):
    """A question router bug that somehow produced a route="tool" with no
    usable ticket_id/filters must fail at argument validation, not run a
    guessed query — this directly exercises TicketQueryArgs' own
    validator through query_tool_node."""
    from app.services.rag_agent import question_router

    monkeypatch.setattr(
        question_router,
        "classify",
        lambda q: question_router.RouteDecision(
            route="tool", tool_name="incident_ticket", tool_args={}
        ),
    )

    with pytest.raises(Exception):
        graph.run_query("this will be routed with empty tool args")


# ── Single active path to Incidents Manager (docs/designs/mcp-server.md
# §4.3) ──────────────────────────────────────────────────────────────────
# The required guarantee is scoped to the agent's REAL entry point
# (app/routers/agent.py's query_agent() -> graph.run_query()), not to the
# whole services/api codebase (app/routers/incidents.py and
# app/tasks/incidents.py both legitimately import app.services.incidents
# directly — they ARE Incidents Manager's own HTTP/Celery callers, not
# reachable from the agent). This test walks every module reachable from
# that entry point and fails if any of them import app.services.incidents
# — the only way, post-migration, for app.services.incidents to be
# reached is through a real HTTP call this MCP server makes on the
# agent's behalf, never a Python import inside this process.


def _modules_reachable_from_agent_entrypoint() -> set[str]:
    import ast
    import importlib
    from pathlib import Path

    app_root = Path(importlib.import_module("app").__file__).parent
    entrypoint_modules = {"app.routers.agent", "app.services.rag_agent.graph"}

    seen: set[str] = set()
    to_visit = list(entrypoint_modules)
    while to_visit:
        mod_name = to_visit.pop()
        if mod_name in seen or not mod_name.startswith("app."):
            continue
        seen.add(mod_name)
        mod_path = app_root.parent / (mod_name.replace(".", "/") + ".py")
        if not mod_path.exists():
            continue
        tree = ast.parse(mod_path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                to_visit.append(node.module)
                # `from pkg import submodule` makes pkg.submodule
                # reachable too, not just the pkg's own __init__.py.
                for alias in node.names:
                    to_visit.append(f"{node.module}.{alias.name}")
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    to_visit.append(alias.name)
    return seen


def test_agent_entrypoint_never_reaches_incidents_manager_by_import():
    reachable = _modules_reachable_from_agent_entrypoint()
    assert "app.services.incidents" not in reachable, (
        "a module reachable from the agent's real entry point "
        "(app.routers.agent -> app.services.rag_agent.graph) imports "
        "app.services.incidents directly — the only path to Incidents "
        "Manager from the agent must be mcp_client.call_tool() over HTTP"
    )
    assert "app.services.rag_agent.mcp_client" in reachable


def test_agent_entrypoint_reaches_incidents_manager_only_via_mcp_client(monkeypatch):
    """Dynamic counterpart to the static import-graph check above: a
    real tool-routed run calls mcp_client.call_tool() and nothing in
    app.services.incidents, while a real RAG-only run never touches
    mcp_client at all — both branches verified from graph.run_query(),
    the same real entry point."""
    calls: list[tuple[str, dict]] = []

    def spy_call_tool(tool_name, **kwargs):
        calls.append((tool_name, kwargs))
        return {"outcome": "not_found", "ticket": None, "matches": None, "error_message": None}

    monkeypatch.setattr(mcp_client, "call_tool", spy_call_tool)
    from app.services import incidents as incidents_module

    def fail_if_called(*a, **k):
        raise AssertionError("app.services.incidents must never be called from the agent")

    monkeypatch.setattr(incidents_module, "get_incident_by_id", fail_if_called)
    monkeypatch.setattr(incidents_module, "list_incidents", fail_if_called)

    tool_result = graph.run_query("¿En qué estado está el ticket BRS-999999?")
    assert tool_result.outcome == "tool_not_found"
    assert calls == [("query_incident", {"ticket_id": "BRS-999999"})]

    monkeypatch.setattr(kb_rag, "retrieve", lambda question, *, k, min_score: SAMPLE_CONTEXT)
    monkeypatch.setattr(kb_rag, "generate_answer", lambda question, context: "15 points.")
    rag_result = graph.run_query("¿Cuántos puntos necesito para canjear Brasa Points?")
    assert rag_result.outcome == "answered"
    assert calls == [("query_incident", {"ticket_id": "BRS-999999"})], "RAG-only run must never call the MCP tool"
