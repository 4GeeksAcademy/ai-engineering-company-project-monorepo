"""Evaluaciones sobre trazas reales guardadas."""

import json
import re
from pathlib import Path

EVIDENCE = Path("data/eval/agent_evidence")


def load_trace(name):
    path = EVIDENCE / f"{name}.json"
    trace = json.loads(path.read_text(encoding="utf-8"))
    assert trace["status"] == "completed"
    return trace


def nodes(trace):
    return [step["node"] for step in trace["steps"]]


def test_valid_question_routing():
    trace = load_trace("valid_question")
    assert nodes(trace) == [
        "receive", "retrieve", "generate"
    ]


def test_empty_question_routing():
    trace = load_trace("empty_question")
    assert nodes(trace) == [
        "receive", "invalid_question"
    ]
    assert "vacia" in trace["answer"].lower()


def test_unknown_question_routing():
    trace = load_trace("unknown_question")
    assert nodes(trace) == [
        "receive", "retrieve", "no_context"
    ]
    assert "informacion suficiente" in trace["answer"].lower()


def test_answer_grounding():
    trace = load_trace("valid_question")
    assert re.search(r"\b50\b", trace["answer"])

    context = next(
        step["output"]["context"]
        for step in trace["steps"]
        if step["node"] == "retrieve"
    )

    assert any(
        chunk.get("source_document") == "loyalty-program"
        and re.search(r"\b50\b", chunk["text"])
        for chunk in context
    )


def test_unique_run_ids():
    traces = [
        load_trace("valid_question"),
        load_trace("empty_question"),
        load_trace("unknown_question"),
    ]
    assert len({t["run_id"] for t in traces}) == 3
