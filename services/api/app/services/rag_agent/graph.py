"""The LangGraph agent itself: state, nodes, conditional routing.

    validate_question
        -> [blank/whitespace-only]           -> END (outcome="validation_error")
        -> [valid question]                  -> classify_route

    classify_route (app/services/rag_agent/question_router.py — deterministic,
                     not an LLM call; see that module's docstring for why)
        -> [route="clarify"]  -> END (outcome="clarification_needed")
        -> [route="rag"]      -> retrieve
        -> [route="tool"]     -> query_tool
        -> [route="both"]     -> query_tool

    query_tool (calls mcp_client.call_tool() against the remote
                incidents-inventory-mcp server — exactly once, never
                raises; always an explicit tool outcome, see mcp_client.py)
        -> [route="tool"]  -> compose_tool_answer -> END
        -> [route="both"]  -> retrieve

    retrieve (calls kb_rag.retrieve() — exactly once per run, regardless of route)
        -> [route="both"]                              -> compose_mixed_answer -> END
        -> [route="rag", context above threshold]      -> generate -> END
        -> [route="rag", no context above threshold]   -> no_info -> END

A retrieval or generation infrastructure failure (Qdrant unreachable, the
embedding/generation gateway down or returning garbage) is never turned
into the no-info/partial answer for the "rag"/"both" routes — `retrieve_node`/
`generate_node`/`compose_mixed_answer_node` let
`kb_rag.RetrievalServiceError`/`GenerationServiceError` propagate out of
`run_query()` as real exceptions, after recording them in the trace
(unchanged from before this task — see this package's README's "Mixing
sources" section for why a *tool* failure, unlike a RAG infra failure, is
instead captured as an explicit, non-raising `ToolOutcome`).

Checkpointing: `run_query()` is the only caller of `_compiled_graph()`,
and always invokes it with `thread_id = run_id` (see tracing.py for how
`run_id` is minted) — one thread per run, so concurrent requests never
share checkpointed state (see checkpointing.py's module docstring for
what "resuming" a checkpointed thread does and does not mean here).
"""

from __future__ import annotations

import threading

from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.services.rag_agent import compose, kb_rag, mcp_client, question_router, tracing
from app.services.rag_agent.checkpointing import get_checkpointer
from app.services.rag_agent.state import AgentState
from app.services.rag_agent.tools.incident_ticket import TicketQueryArgs
from app.services.rag_agent.tools.inventory import InventoryQueryArgs, filter_products

_lock = threading.Lock()
_compiled: CompiledStateGraph | None = None


def _run_id(config: RunnableConfig) -> str:
    return config["configurable"]["thread_id"]


def validate_question_node(state: AgentState, config: RunnableConfig) -> dict:
    run_id = _run_id(config)
    started_at = tracing.now()
    question = state.get("question", "")
    is_blank = not isinstance(question, str) or not question.strip()
    output: dict = (
        {"validation_error": "Question must not be empty.", "outcome": "validation_error"}
        if is_blank
        else {"validation_error": None}
    )
    tracing.record_node(run_id, "validate_question", started_at=started_at, output=output)
    return output


def _route_after_validation(state: AgentState, config: RunnableConfig) -> str:
    decision = END if state.get("validation_error") else "classify_route"
    tracing.record_routing(_run_id(config), "validate_question", str(decision))
    if decision == END:
        tracing.finish_run(_run_id(config), outcome="validation_error", final_answer=None)
    return decision


def classify_route_node(state: AgentState, config: RunnableConfig) -> dict:
    run_id = _run_id(config)
    started_at = tracing.now()
    decision = question_router.classify(state["question"])

    output: dict = {"route": decision.route, "tool_name": decision.tool_name, "tool_args": decision.tool_args}
    if decision.route == "clarify":
        output["answer"] = decision.clarification
        output["outcome"] = "clarification_needed"
    tracing.record_node(run_id, "classify_route", started_at=started_at, output=output)
    return output


def _route_after_classification(state: AgentState, config: RunnableConfig) -> str:
    route = state["route"]
    decision = {"rag": "retrieve", "tool": "query_tool", "both": "query_tool", "clarify": END}[route]
    tracing.record_routing(_run_id(config), "classify_route", str(decision))
    if decision == END:
        tracing.finish_run(run_id=_run_id(config), outcome="clarification_needed", final_answer=state.get("answer"))
    return decision


def query_tool_node(state: AgentState, config: RunnableConfig) -> dict:
    """Calls Incidents Manager / Inventory ONLY through mcp_client.py —
    the remote incidents-inventory-mcp server (docs/designs/
    mcp-server.md §4). There is no in-process fallback: a transport-level
    failure (the MCP server unreachable, a connection reset) is caught
    here and mapped to the same explicit, non-raising tool-outcome
    vocabulary the MCP server's own backend_client already uses for its
    own internal timeouts/errors — never propagated as a raw exception,
    and never allowed to leak connection/credential detail into the
    answer (see compose.py's fixed failure sentences).
    """
    run_id = _run_id(config)
    started_at = tracing.now()
    tool_name = state["tool_name"]
    raw_args = state["tool_args"] or {}

    if tool_name == "incident_ticket":
        validated = TicketQueryArgs.model_validate(raw_args)
        try:
            tool_result = mcp_client.call_tool("query_incident", **validated.model_dump(exclude_none=True))
        except TimeoutError:
            tool_result = {"outcome": "timeout", "ticket": None, "matches": None, "error_message": "Ticket lookup timed out"}
        except Exception:
            tool_result = {
                "outcome": "error",
                "ticket": None,
                "matches": None,
                "error_message": "The ticket system could not be reached right now",
            }
    else:
        validated = InventoryQueryArgs.model_validate(raw_args)
        try:
            catalog_result = mcp_client.call_tool("list_inventory_products")
        except TimeoutError:
            tool_result = {"outcome": "timeout", "product": None, "matches": None, "error_message": "Inventory lookup timed out"}
        except Exception:
            tool_result = {
                "outcome": "error",
                "product": None,
                "matches": None,
                "error_message": "The inventory system could not be reached right now",
            }
        else:
            if catalog_result["outcome"] == "found":
                # O-8: list_inventory_products returns the full,
                # unfiltered catalog (the real REST endpoint has no
                # query params) — the router's own filter criteria are
                # applied here, agent-side, before compose.py ever sees
                # a result. External MCP clients never see this filter.
                tool_result = filter_products(catalog_result["products"], validated)
            else:
                tool_result = {
                    "outcome": catalog_result["outcome"],
                    "product": None,
                    "matches": None,
                    "error_message": catalog_result.get("error_message"),
                }

    output = {
        "tool": tool_name,
        "args": raw_args,
        "outcome": tool_result["outcome"],
        "found": tool_result["outcome"] == "found",
    }
    tracing.record_node(run_id, "query_tool", started_at=started_at, output=output)
    return {"tool_result": tool_result}


def _route_after_tool(state: AgentState, config: RunnableConfig) -> str:
    decision = "retrieve" if state["route"] == "both" else "compose_tool_answer"
    tracing.record_routing(_run_id(config), "query_tool", decision)
    return decision


def compose_tool_answer_node(state: AgentState, config: RunnableConfig) -> dict:
    run_id = _run_id(config)
    started_at = tracing.now()
    answer, outcome = compose.compose_tool_only_answer(state["tool_name"], state["tool_result"])
    output = {"answer": answer, "outcome": outcome}
    tracing.record_node(run_id, "compose_tool_answer", started_at=started_at, output=output)
    tracing.finish_run(run_id, outcome=outcome, final_answer=answer)
    return output


def retrieve_node(state: AgentState, config: RunnableConfig) -> dict:
    run_id = _run_id(config)
    started_at = tracing.now()
    try:
        context = kb_rag.retrieve(
            state["question"],
            k=kb_rag.DEFAULT_TOP_K,
            min_score=kb_rag.DEFAULT_MIN_SCORE,
        )
    except kb_rag.RetrievalServiceError as exc:
        tracing.record_node(run_id, "retrieve", started_at=started_at, output={}, error=exc)
        tracing.finish_run(run_id, outcome=None, final_answer=None, error=exc)
        raise
    # Source identifiers + the context itself, for grounding verification
    # (see tracing.py's record_node docstring) — these are internal
    # company document chunks, not secrets.
    tracing.record_node(run_id, "retrieve", started_at=started_at, output={"context": context})
    return {"context": context}


def _route_after_retrieval(state: AgentState, config: RunnableConfig) -> str:
    if state["route"] == "both":
        decision = "compose_mixed_answer"
    else:
        decision = "generate" if state.get("context") else "no_info"
    tracing.record_routing(_run_id(config), "retrieve", decision)
    return decision


def generate_node(state: AgentState, config: RunnableConfig) -> dict:
    run_id = _run_id(config)
    started_at = tracing.now()
    try:
        answer = kb_rag.generate_answer(state["question"], state["context"])
    except kb_rag.GenerationServiceError as exc:
        tracing.record_node(run_id, "generate", started_at=started_at, output={}, error=exc)
        tracing.finish_run(run_id, outcome=None, final_answer=None, error=exc)
        raise
    output = {"answer": answer, "outcome": "answered"}
    tracing.record_node(run_id, "generate", started_at=started_at, output=output)
    tracing.finish_run(run_id, outcome="answered", final_answer=answer)
    return output


def no_info_node(state: AgentState, config: RunnableConfig) -> dict:
    run_id = _run_id(config)
    started_at = tracing.now()
    answer = kb_rag.NO_CONTEXT_MESSAGE
    output = {"answer": answer, "outcome": "no_context"}
    tracing.record_node(run_id, "no_info", started_at=started_at, output=output)
    tracing.finish_run(run_id, outcome="no_context", final_answer=answer)
    return output


def compose_mixed_answer_node(state: AgentState, config: RunnableConfig) -> dict:
    run_id = _run_id(config)
    started_at = tracing.now()
    try:
        answer, outcome = compose.compose_mixed_answer(
            state["question"], state["tool_name"], state["tool_result"], state.get("context") or []
        )
    except kb_rag.GenerationServiceError as exc:
        tracing.record_node(run_id, "compose_mixed_answer", started_at=started_at, output={}, error=exc)
        tracing.finish_run(run_id, outcome=None, final_answer=None, error=exc)
        raise
    output = {"answer": answer, "outcome": outcome}
    tracing.record_node(run_id, "compose_mixed_answer", started_at=started_at, output=output)
    tracing.finish_run(run_id, outcome=outcome, final_answer=answer)
    return output


def build_graph() -> StateGraph:
    """Builds (but does not compile) the graph — exposed separately from
    `_compiled_graph()` so tests can validate structure (e.g. LangGraph's
    own compile-time checks for invalid node references or unreachable
    nodes) without going through the process-wide singleton.
    """
    graph = StateGraph(AgentState)
    graph.add_node("validate_question", validate_question_node)
    graph.add_node("classify_route", classify_route_node)
    graph.add_node("query_tool", query_tool_node)
    graph.add_node("compose_tool_answer", compose_tool_answer_node)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("generate", generate_node)
    graph.add_node("no_info", no_info_node)
    graph.add_node("compose_mixed_answer", compose_mixed_answer_node)

    graph.set_entry_point("validate_question")
    graph.add_conditional_edges(
        "validate_question", _route_after_validation, {END: END, "classify_route": "classify_route"}
    )
    graph.add_conditional_edges(
        "classify_route",
        _route_after_classification,
        {END: END, "retrieve": "retrieve", "query_tool": "query_tool"},
    )
    graph.add_conditional_edges(
        "query_tool", _route_after_tool, {"retrieve": "retrieve", "compose_tool_answer": "compose_tool_answer"}
    )
    graph.add_conditional_edges(
        "retrieve",
        _route_after_retrieval,
        {"generate": "generate", "no_info": "no_info", "compose_mixed_answer": "compose_mixed_answer"},
    )
    graph.add_edge("generate", END)
    graph.add_edge("no_info", END)
    graph.add_edge("compose_tool_answer", END)
    graph.add_edge("compose_mixed_answer", END)
    return graph


def _compiled_graph() -> CompiledStateGraph:
    """Compiled once per process (compilation runs LangGraph's own
    structural validation — invalid node references or unreachable nodes
    fail here, at import/first-use time, never per-request) and reused —
    same singleton pattern as checkpointing.get_checkpointer().
    """
    global _compiled
    if _compiled is not None:
        return _compiled
    with _lock:
        if _compiled is None:
            _compiled = build_graph().compile(checkpointer=get_checkpointer())
    return _compiled


def reset_compiled_graph_for_tests() -> None:
    global _compiled
    with _lock:
        _compiled = None


class AgentRunResult:
    """Plain return value for `run_query()` — never a LangGraph-internal
    object, so the router (app/routers/agent.py) only ever serializes
    known, stable fields."""

    __slots__ = ("run_id", "answer", "outcome", "validation_error")

    def __init__(self, run_id: str, answer: str | None, outcome: str | None, validation_error: str | None):
        self.run_id = run_id
        self.answer = answer
        self.outcome = outcome
        self.validation_error = validation_error


def run_query(question: str) -> AgentRunResult:
    """Compiles (once) and invokes the graph for one question. Raises
    `kb_rag.RetrievalServiceError`/`GenerationServiceError` straight
    through on a RAG infrastructure failure — the caller (the API
    router) decides how to turn that into an HTTP response; this
    function never swallows it into a misleading "no relevant
    information" result. A *tool* failure (timeout/error/not found/
    access denied) never raises — it is already captured as an explicit
    outcome by the time this function returns (see query_tool_node).
    """
    run_id = tracing.start_run(question)
    graph = _compiled_graph()
    final_state = graph.invoke(
        {"question": question},
        config={"configurable": {"thread_id": run_id}},
    )
    return AgentRunResult(
        run_id=run_id,
        answer=final_state.get("answer"),
        outcome=final_state.get("outcome"),
        validation_error=final_state.get("validation_error"),
    )
