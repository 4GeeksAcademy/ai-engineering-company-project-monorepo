"""Composicion de respuestas de distintas fuentes."""

from services.agent.routing import detect_sources


def prepare_sources(state):
    return {
        "pending_sources": detect_sources(state["question"]),
        "partial_answers": [],
    }


def collect_answer(state):
    answers = list(state.get("partial_answers", []))
    answers.append(state.get("answer", ""))

    return {
        "partial_answers": answers,
        "pending_sources": state["pending_sources"][1:],
    }


def next_source(state):
    pending = state.get("pending_sources", [])

    if not pending:
        return "combined_response"

    return {
        "tickets": "ticket_lookup",
        "inventory": "inventory_lookup",
        "rag": "retrieve",
    }[pending[0]]


def combined_response(state):
    return {
        "answer": "\n\n".join(
            answer
            for answer in state["partial_answers"]
            if answer
        )
    }
