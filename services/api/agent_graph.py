"""LangGraph flow for HealthCore policy questions."""

from __future__ import annotations

import asyncio
import json
import os
import re
from threading import RLock
from typing import Any, Literal, TypedDict
from uuid import uuid4

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langchain_mcp_adapters.client import MultiServerMCPClient

from data.pipelines.rag import generate_answer, retrieve


class AgentState(TypedDict, total=False):
    question: str
    context: list[dict[str, Any]]
    answer: str
    error: str
    trace: list[dict[str, Any]]


class AgentGraphError(RuntimeError):
    """Raised when a graph run cannot produce a result."""


class TraceStore:
    """In-process queryable trace store for development and evaluation."""

    def __init__(self) -> None:
        self._runs: dict[str, dict[str, Any]] = {}
        self._lock = RLock()

    def save(self, run_id: str, trace: list[dict[str, Any]], answer: str = "", error: str = "") -> None:
        with self._lock:
            self._runs[run_id] = {
                "run_id": run_id, "trace": trace, "answer": answer, "error": error}

    def get(self, run_id: str) -> dict[str, Any] | None:
        with self._lock:
            record = self._runs.get(run_id)
            return {**record, "trace": list(record["trace"])} if record else None


TRACE_STORE = TraceStore()
CHECKPOINTER = MemorySaver()
INCIDENT_ID_PATTERN = re.compile(
    r"\b(?:incident|ticket)\s*(?:id\s*)?(?:#\s*)?(\d+)\b", re.IGNORECASE)


def _record(trace: list[dict[str, Any]], node: str, produced: str) -> list[dict[str, Any]]:
    return [*trace, {"node": node, "produced": produced}]


def receive_node(state: AgentState) -> AgentState:
    question = str(state.get("question", "")).strip()
    trace = _record(state.get("trace", []), "receive",
                    "valid question" if question else "blank question")
    return {"question": question, "context": [], "answer": "", "error": "", "trace": trace}


def route_receive(state: AgentState) -> Literal["retrieve", "incident_lookup", "error"]:
    if not state["question"]:
        return "error"
    if INCIDENT_ID_PATTERN.search(state["question"]):
        return "incident_lookup"
    return "retrieve"


async def _call_incident_mcp(incident_id: int) -> Any:
    server_url = os.getenv("MCP_AGENT_URL")
    access_token = os.getenv("MCP_AGENT_ACCESS_TOKEN")
    if not server_url or not access_token:
        raise RuntimeError("MCP incident lookup is not configured")
    client = MultiServerMCPClient({
        "healthcore": {
            "transport": "http",
            "url": server_url,
            "headers": {"Authorization": f"Bearer {access_token}"},
        },
    })
    tools = await client.get_tools(server_name="healthcore")
    status_tool = next((tool for tool in tools if tool.name ==
                       "manage_incident_ticket"), None)
    if status_tool is None:
        raise RuntimeError("MCP incident status tool is unavailable")
    return await status_tool.ainvoke({"action": "get_status", "incident_id": incident_id})


def lookup_incident_status(incident_id: int) -> str:
    result = asyncio.run(_call_incident_mcp(incident_id))
    if isinstance(result, str):
        result = json.loads(result)
    if not isinstance(result, dict) or result.get("error_code") or not result.get("status"):
        raise RuntimeError("MCP incident status lookup failed")
    return f"Incident {incident_id} is currently {result['status']}."


def incident_lookup_node(state: AgentState) -> AgentState:
    match = INCIDENT_ID_PATTERN.search(state["question"])
    if match is None:
        return {
            **state,
            "answer": "Please include an incident ID so I can check its current status.",
            "trace": _record(state.get("trace", []), "mcp_incident", "missing incident ID"),
        }
    incident_id = int(match.group(1))
    try:
        answer = lookup_incident_status(incident_id)
        produced = "incident status retrieved via MCP"
    except Exception:
        answer = "I could not retrieve that incident status right now. Please try again later."
        produced = "MCP lookup unavailable; returned a safe fallback"
    return {
        **state,
        "answer": answer,
        "trace": _record(state.get("trace", []), "mcp_incident", produced),
    }


def retrieve_node(state: AgentState) -> AgentState:
    context = retrieve(state["question"])
    produced = f"retrieved {len(context)} grounded chunk(s)"
    return {
        **state,
        "context": context,
        "trace": _record(state.get("trace", []), "retrieve", produced),
    }


def route_retrieval(state: AgentState) -> Literal["generate", "no_context"]:
    return "generate" if state.get("context") else "no_context"


def generate_node(state: AgentState) -> AgentState:
    answer = generate_answer(state["question"], state["context"])
    return {
        **state,
        "answer": answer,
        "trace": _record(state.get("trace", []), "generate", "generated grounded answer"),
    }


def no_context_node(state: AgentState) -> AgentState:
    answer = "I don't have enough HealthCore knowledge in the current policy library to answer that safely. Please verify it with the appropriate HealthCore team."
    return {
        **state,
        "answer": answer,
        "trace": _record(state.get("trace", []), "no_context", "answered honestly with no context"),
    }


def error_node(state: AgentState) -> AgentState:
    error = "The question cannot be blank."
    return {
        **state,
        "error": error,
        "trace": _record(state.get("trace", []), "error", error),
    }


def build_agent_graph():
    """Build and compile the graph before any run."""
    graph = StateGraph(AgentState)
    graph.add_node("receive", receive_node)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("mcp_incident", incident_lookup_node)
    graph.add_node("generate", generate_node)
    graph.add_node("no_context", no_context_node)
    graph.add_node("error", error_node)

    graph.add_edge(START, "receive")
    graph.add_conditional_edges(
        "receive",
        route_receive,
        {"retrieve": "retrieve", "incident_lookup": "mcp_incident", "error": "error"},
    )
    graph.add_conditional_edges("retrieve", route_retrieval, {
                                "generate": "generate", "no_context": "no_context"})
    graph.add_edge("generate", END)
    graph.add_edge("mcp_incident", END)
    graph.add_edge("no_context", END)
    graph.add_edge("error", END)

    compiled = graph.compile(checkpointer=CHECKPOINTER)
    if not hasattr(compiled, "invoke"):
        raise AgentGraphError(
            "Compiled LangGraph is missing the invoke entry point")
    return compiled


AGENT_GRAPH = build_agent_graph()


def get_checkpoint(run_id: str) -> dict[str, Any] | None:
    """Return a checkpoint summary for a run when one exists."""
    config = {"configurable": {"thread_id": run_id}}
    checkpoint = CHECKPOINTER.get_tuple(config)
    if checkpoint is None:
        return None
    checkpoint_id = checkpoint.checkpoint.get("id")
    return {
        "run_id": run_id,
        "checkpoint_id": str(checkpoint_id) if checkpoint_id else None,
    }


def run_agent_graph(question: str) -> dict[str, Any]:
    """Invoke the compiled graph once and persist a queryable trace."""
    run_id = str(uuid4())
    config = {"configurable": {"thread_id": run_id}}
    try:
        result = AGENT_GRAPH.invoke(
            {"question": question, "trace": []},
            config=config,
        )
    except Exception as error:
        trace = [{"node": "graph", "produced": "run failed"}]
        TRACE_STORE.save(
            run_id, trace, error="The agent could not complete the request.")
        raise AgentGraphError(
            "The agent could not complete the request") from error

    trace = result.get("trace", [])
    answer = result.get("answer", "")
    error = result.get("error", "")
    TRACE_STORE.save(run_id, trace, answer=answer, error=error)
    return {"run_id": run_id, "answer": answer, "error": error, "trace": trace}


def get_agent_trace(run_id: str) -> dict[str, Any] | None:
    return TRACE_STORE.get(run_id)
