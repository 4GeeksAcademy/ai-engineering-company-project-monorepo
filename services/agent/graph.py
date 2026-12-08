"""Agente de soporte de Brasaland."""

import os
from time import perf_counter
from functools import wraps
from typing import TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

from data.pipelines.rag import (
    retrieve,
    generate_answer,
    NO_CONTEXT,
)



from services.agent.ticket_nodes import (
    extract_ticket_id,
    ticket_node,
    ticket_response,
    ticket_fallback,
    route_ticket_result,
)


from services.agent.inventory_nodes import (
    extract_product,
    inventory_node,
    inventory_response,
    inventory_fallback,
    route_inventory_result,
)


from services.agent.combined_nodes import (
    prepare_sources,
    collect_answer,
    next_source,
    combined_response,
)
from services.agent.routing import detect_sources, rag_question

class AgentState(TypedDict, total=False):
    question: str
    context: list[dict]
    answer: str
    ticket_result: dict
    inventory_result: dict
    pending_sources: list[str]
    partial_answers: list[str]
    node_duration_ms: float



def timed_node(function):
    @wraps(function)
    def wrapper(state):
        started = perf_counter()
        result = function(state)
        result["node_duration_ms"] = round(
            (perf_counter() - started) * 1000, 3
        )
        return result
    return wrapper


@timed_node
def receive_question(state: AgentState):
    return {"question": state["question"].strip()}


def route_question(state: AgentState):
    if not state["question"]:
        return "invalid_question"
    if len(detect_sources(state["question"])) > 1:
        return "prepare_sources"
    if extract_ticket_id(state["question"]) is not None:
        return "ticket_lookup"
    if extract_product(state["question"]) is not None:
        return "inventory_lookup"
    return "retrieve"


@timed_node
def invalid_question(state: AgentState):
    return {"answer": "La pregunta no puede estar vacia."}


@timed_node
def retrieve_node(state: AgentState):
    context = retrieve(
        rag_question(state["question"]) if state.get("pending_sources") else state["question"],
        k=5,
        min_score=float(os.getenv("RAG_MIN_SCORE", "0.45")),
    )
    return {"context": context}


def route_context(state: AgentState):
    if state.get("context"):
        return "generate"
    return "no_context"


@timed_node
def generate_node(state: AgentState):
    return {
        "answer": generate_answer(
            rag_question(state["question"]) if state.get("pending_sources") else state["question"],
            state["context"],
        )
    }


@timed_node
def no_context_node(state: AgentState):
    return {"answer": NO_CONTEXT}


def after_answer(state):
    if state.get("pending_sources"):
        return "collect_answer"
    return END


def build_graph(checkpointer=None):
    graph = StateGraph(AgentState)

    graph.add_node("receive", receive_question)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("generate", generate_node)
    graph.add_node("invalid_question", invalid_question)
    graph.add_node("no_context", no_context_node)


    graph.add_node("ticket_lookup", timed_node(ticket_node))
    graph.add_node("ticket_response", timed_node(ticket_response))
    graph.add_node("ticket_fallback", timed_node(ticket_fallback))

    graph.add_conditional_edges(
        "ticket_lookup",
        route_ticket_result,
        {
            "ticket_response": "ticket_response",
            "ticket_fallback": "ticket_fallback",
        },
    )

    graph.add_conditional_edges("ticket_response", after_answer, {"collect_answer": "collect_answer", END: END})
    graph.add_conditional_edges("ticket_fallback", after_answer, {"collect_answer": "collect_answer", END: END})


    graph.add_node("inventory_lookup", timed_node(inventory_node))
    graph.add_node("inventory_response", timed_node(inventory_response))
    graph.add_node("inventory_fallback", timed_node(inventory_fallback))

    graph.add_conditional_edges(
        "inventory_lookup",
        route_inventory_result,
        {
            "inventory_response": "inventory_response",
            "inventory_fallback": "inventory_fallback",
        },
    )

    graph.add_conditional_edges("inventory_response", after_answer, {"collect_answer": "collect_answer", END: END})
    graph.add_conditional_edges("inventory_fallback", after_answer, {"collect_answer": "collect_answer", END: END})


    graph.add_node("prepare_sources", timed_node(prepare_sources))
    graph.add_node("collect_answer", timed_node(collect_answer))
    graph.add_node("combined_response", timed_node(combined_response))


    destinations = {
        "ticket_lookup": "ticket_lookup",
        "inventory_lookup": "inventory_lookup",
        "retrieve": "retrieve",
        "combined_response": "combined_response",
    }

    graph.add_conditional_edges(
        "prepare_sources", next_source, destinations
    )
    graph.add_conditional_edges(
        "collect_answer", next_source, destinations
    )
    graph.add_edge("combined_response", END)

    graph.add_edge(START, "receive")

    graph.add_conditional_edges(
        "receive",
        route_question,
        {
            "invalid_question": "invalid_question",
            "prepare_sources": "prepare_sources",
            "retrieve": "retrieve",
            "ticket_lookup": "ticket_lookup",
            "inventory_lookup": "inventory_lookup",
        },
    )

    graph.add_conditional_edges(
        "retrieve",
        route_context,
        {
            "generate": "generate",
            "no_context": "no_context",
        },
    )

    graph.add_conditional_edges("generate", after_answer, {"collect_answer": "collect_answer", END: END})
    graph.add_edge("invalid_question", END)
    graph.add_conditional_edges("no_context", after_answer, {"collect_answer": "collect_answer", END: END})

    return graph.compile(
        checkpointer=checkpointer
        if checkpointer is not None
        else InMemorySaver()
    )


from services.agent.persistence import create_checkpointer

agent_graph = build_graph(create_checkpointer())
