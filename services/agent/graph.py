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


class AgentState(TypedDict, total=False):
    question: str
    context: list[dict]
    answer: str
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
    return "retrieve"


@timed_node
def invalid_question(state: AgentState):
    return {"answer": "La pregunta no puede estar vacia."}


@timed_node
def retrieve_node(state: AgentState):
    context = retrieve(
        state["question"],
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
            state["question"],
            state["context"],
        )
    }


@timed_node
def no_context_node(state: AgentState):
    return {"answer": NO_CONTEXT}


def build_graph(checkpointer=None):
    graph = StateGraph(AgentState)

    graph.add_node("receive", receive_question)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("generate", generate_node)
    graph.add_node("invalid_question", invalid_question)
    graph.add_node("no_context", no_context_node)

    graph.add_edge(START, "receive")

    graph.add_conditional_edges(
        "receive",
        route_question,
        {
            "invalid_question": "invalid_question",
            "retrieve": "retrieve",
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

    graph.add_edge("generate", END)
    graph.add_edge("invalid_question", END)
    graph.add_edge("no_context", END)

    return graph.compile(
        checkpointer=checkpointer
        if checkpointer is not None
        else InMemorySaver()
    )


from services.agent.persistence import create_checkpointer

agent_graph = build_graph(create_checkpointer())
