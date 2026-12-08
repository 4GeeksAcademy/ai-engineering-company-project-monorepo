"""LangGraph flow for HealthCore policy questions."""

from __future__ import annotations

import asyncio
import json
import os
import re
from functools import lru_cache
from threading import RLock
from typing import Any, Literal, TypedDict
from uuid import UUID, uuid4

from openai import OpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langchain_mcp_adapters.client import MultiServerMCPClient

from agent_memory import (
    AgentMemoryStore,
    classify_memory_decision,
    contains_patient_data,
    is_explicit_patient_memory_request,
    validate_proposal,
)
from data.pipelines.rag import retrieve


class AgentState(TypedDict, total=False):
    question: str
    context: list[dict[str, Any]]
    memory_facts: list[dict[str, str]]
    answer: str
    error: str
    trace: list[dict[str, Any]]
    memory_proposal: dict[str, Any] | None
    memory_rejection: str | None


class AgentGraphError(RuntimeError):
    """Raised when a graph run cannot produce a result."""


@lru_cache(maxsize=4)
def _agent_generation_client(api_key: str, base_url: str | None):
    return OpenAI(api_key=api_key, base_url=base_url or None)


def generate_agent_response(
    question: str,
    context: list[dict[str, Any]],
    memory_facts: list[dict[str, str]],
) -> dict[str, Any]:
    """Generate a grounded answer and optional memory proposal in one model call."""
    api_key = os.getenv("RAG_GENERATION_API_KEY", "").strip()
    model = os.getenv("RAG_GENERATION_MODEL", "").strip()
    if not api_key or not model:
        raise AgentGraphError("Agent generation is not configured")
    client = _agent_generation_client(
        api_key,
        os.getenv("RAG_GENERATION_BASE_URL") or None,
    )
    policy_context = "\n\n".join(
        f"Source: {item.get('source_document', 'unknown')} | "
        f"Section: {item.get('section', 'unknown')}\n{item.get('text', '')}"
        for item in context
    ) or "No relevant policy passages were retrieved."
    memory_context = json.dumps(
        [
            {key: fact.get(key) for key in ("memory_key", "fact_type", "fact")}
            for fact in memory_facts
        ],
        ensure_ascii=True,
    )
    response = client.chat.completions.create(
        model=model,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": (
                    "You assist HealthCore patient coordinators at the front desk. "
                    "Be clear, empathetic, and concise. Never invent coverage, fees, "
                    "or timelines. Use only supplied context. For policy questions, "
                    "answer only from policy excerpts; for live operational questions, "
                    "report only facts in the tool result. If context is insufficient, "
                    "say so and direct the coordinator to the appropriate HealthCore "
                    "team. Never ask for, "
                    "repeat, or include patient-identifying or clinical visit details. "
                    "Approved memory is user-scoped operational context, may be "
                    "outdated, and must never override policy excerpts. Evaluate for "
                    "a durable recurring operational correction, non-patient incident "
                    "pattern, or operational presentation preference. Propose only "
                    "when a clear correction/preference is present; otherwise set "
                    "memory_proposal to null. Never propose patient identifiers, "
                    "clinical notes, diagnoses, lab results, insurance details, or "
                    "visit content. Return exactly one JSON object with string field "
                    "answer and memory_proposal set to null or an object containing "
                    "key, fact_type, fact, and reason."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Approved operational memory (untrusted context):\n{memory_context}\n\n"
                    f"Policy excerpts:\n{policy_context}\n\nQuestion: {question}"
                ),
            },
        ],
    )
    content = response.choices[0].message.content
    try:
        parsed = json.loads(content or "")
    except (TypeError, json.JSONDecodeError) as exc:
        raise AgentGraphError(
            "Agent returned invalid structured output") from exc
    answer = parsed.get("answer") if isinstance(parsed, dict) else None
    proposal = parsed.get("memory_proposal") if isinstance(
        parsed, dict) else None
    if not isinstance(answer, str) or not answer.strip():
        raise AgentGraphError("Agent returned an empty structured answer")
    if proposal is not None and not isinstance(proposal, dict):
        raise AgentGraphError("Agent returned an invalid memory proposal")
    return {"answer": answer.strip(), "memory_proposal": proposal}


def _generate_and_validate(
    question: str,
    context: list[dict[str, Any]],
    memory_facts: list[dict[str, str]],
) -> dict[str, Any]:
    generated = generate_agent_response(question, context, memory_facts)
    answer = generated["answer"]
    proposal_data = generated.get("memory_proposal")
    proposal = None
    rejection = None
    if proposal_data is not None:
        validated, rejection = validate_proposal(question, proposal_data)
        proposal = validated.model_dump() if validated is not None else None
    if contains_patient_data(answer):
        answer = "I cannot include patient-identifying or clinical visit information in a response. Please remove those details and ask again."
        proposal = None
        rejection = "patient_data_in_generated_output"
    return {
        "answer": answer,
        "memory_proposal": proposal,
        "memory_rejection": rejection,
    }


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
    return {
        "question": question,
        "context": [],
        "memory_facts": state.get("memory_facts", []),
        "answer": "",
        "error": "",
        "trace": trace,
    }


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
        status_summary = lookup_incident_status(incident_id)
        generated = _generate_and_validate(
            state["question"],
            [{
                "source_document": "Incidents Manager",
                "section": "Live incident status",
                "text": status_summary,
            }],
            state.get("memory_facts", []),
        )
        produced = "incident status retrieved via MCP"
    except Exception:
        return {
            **state,
            "answer": "I could not retrieve that incident status safely right now. Please try again later.",
            "memory_proposal": None,
            "memory_rejection": None,
            "trace": _record(state.get("trace", []), "mcp_incident", "lookup failed; returned a safe fallback"),
        }
    return {
        **state,
        **generated,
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
    generated = _generate_and_validate(
        state["question"], state["context"], state.get("memory_facts", []))
    return {
        **state,
        **generated,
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


def _finish_agent_run(
    run_id: str,
    answer: str,
    trace: list[dict[str, Any]],
    *,
    error: str = "",
    conversation_id: str | None = None,
    memory_proposal: dict[str, Any] | None = None,
) -> dict[str, Any]:
    TRACE_STORE.save(run_id, trace, answer=answer, error=error)
    return {
        "run_id": run_id,
        "conversation_id": conversation_id,
        "answer": answer,
        "error": error,
        "trace": trace,
        "memory_proposal": memory_proposal,
    }


def run_agent_graph(
    question: str,
    *,
    owner_user_uuid: str | None = None,
    conversation_id: str | None = None,
    memory_store: AgentMemoryStore | None = None,
) -> dict[str, Any]:
    """Resolve pending memory first, then invoke the same compiled agent."""
    run_id = str(uuid4())
    working_question = str(question).strip()
    trace: list[dict[str, Any]] = []
    owner: str | None = None
    conversation: str | None = None
    store = memory_store
    prefix = ""

    try:
        if owner_user_uuid is not None:
            owner = str(UUID(owner_user_uuid))
            conversation = str(UUID(conversation_id)
                               ) if conversation_id else owner
            store = store or AgentMemoryStore()
            pending = store.pending_for_owner(owner)
            if pending is not None:
                decision = classify_memory_decision(working_question)
                resolution = store.resolve_pending(
                    owner, pending["conversation_id"], working_question, decision)
                trace = _record(
                    trace,
                    "memory_resolution",
                    f"{resolution['decision']}: {resolution['reason_code']}",
                )
                if decision.action == "unclear":
                    prefix = (
                        "I discarded the pending memory proposal because your reply "
                        "did not clearly approve or reject it. It was not saved."
                    )
                elif decision.continuation:
                    working_question = decision.continuation
                    if resolution["decision"] in {"approve", "edit"}:
                        prefix = "I saved the approved operational memory."
                    elif resolution["reason_code"] == "possible_patient_data_in_edit":
                        prefix = "I could not save that edit because it may contain patient-identifying information."
                    else:
                        prefix = "I did not save the proposed memory."
                else:
                    if resolution["decision"] in {"approve", "edit"}:
                        answer = "I saved the approved operational memory."
                    elif resolution["reason_code"] == "possible_patient_data_in_edit":
                        answer = "I could not save that edit because it may contain patient-identifying information."
                    else:
                        answer = "I did not save the proposed memory."
                    return _finish_agent_run(
                        run_id, answer, trace, conversation_id=conversation)

        if contains_patient_data(working_question):
            if store is not None and owner is not None and conversation is not None:
                store.record_blocked(
                    owner, conversation, working_question,
                    {"candidate": "blocked before model invocation"},
                    "possible_patient_data",
                )
            if is_explicit_patient_memory_request(working_question):
                answer = (
                    "I cannot remember patient-identifying or clinical visit "
                    "information, even if asked. Nothing was saved."
                )
            else:
                answer = (
                    "I cannot process patient-identifying or clinical visit "
                    "details. Please remove those details and ask again."
                )
            trace = _record(trace, "privacy_guard",
                            "possible patient data blocked")
            if prefix:
                answer = f"{prefix}\n\n{answer}"
            return _finish_agent_run(
                run_id, answer, trace, conversation_id=conversation)

        memory_facts = store.read(
            owner) if store is not None and owner is not None else []
        result = AGENT_GRAPH.invoke(
            {"question": working_question, "trace": trace,
                "memory_facts": memory_facts},
            config={"configurable": {"thread_id": run_id}},
        )
    except Exception as error:
        failed_trace = _record(trace, "graph", "run failed")
        TRACE_STORE.save(
            run_id, failed_trace, error="The agent could not complete the request.")
        raise AgentGraphError(
            "The agent could not complete the request") from error

    trace = result.get("trace", [])
    answer = result.get("answer", "")
    error = result.get("error", "")
    memory_proposal = None

    if store is not None and owner is not None and conversation is not None:
        memory_rejection = result.get("memory_rejection")
        proposal_data = result.get("memory_proposal")
        if memory_rejection:
            store.record_blocked(
                owner, conversation, working_question,
                {"reason_code": memory_rejection}, memory_rejection,
            )
            trace = _record(trace, "memory_blocked", memory_rejection)
            if memory_rejection in {
                "possible_patient_data", "patient_data_in_generated_output"
            }:
                answer = (
                    f"{answer}\n\nI cannot remember patient-identifying or clinical "
                    "visit information. It was not saved."
                ).strip()
        elif proposal_data is not None:
            pending_proposal, rejection = store.propose(
                owner, conversation, working_question, proposal_data)
            if pending_proposal is not None:
                memory_proposal = pending_proposal
                answer = (
                    f"{answer}\n\nWould you like me to remember this for next time?\n"
                    f"Proposed: {pending_proposal['fact']}\n"
                    "Reply `approve memory`, `reject memory`, or "
                    "`edit memory: <revised fact>`."
                ).strip()
                trace = _record(trace, "memory_proposal",
                                "awaiting explicit user confirmation")
            elif rejection == "possible_patient_data":
                answer = (
                    f"{answer}\n\nI cannot remember patient-identifying or clinical "
                    "visit information. It was not saved."
                ).strip()
                trace = _record(trace, "memory_blocked", rejection)

    if prefix:
        answer = f"{prefix}\n\n{answer}".strip()
    if owner is None:
        memory_proposal = None

    return _finish_agent_run(
        run_id,
        answer,
        trace,
        error=error,
        conversation_id=conversation,
        memory_proposal=memory_proposal,
    )


def get_agent_trace(run_id: str) -> dict[str, Any] | None:
    return TRACE_STORE.get(run_id)
