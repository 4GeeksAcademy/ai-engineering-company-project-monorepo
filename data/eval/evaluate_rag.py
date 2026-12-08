"""Measure source-and-passage Recall@3 against the HealthCore golden questions."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

from data.pipelines.rag import retrieve

EVAL_PATH = Path(__file__).with_name("test-queries.json")
RECALL_AT_3_TARGET = 0.8


def evaluate_recall_at_3(
    records: list[dict[str, Any]] | None = None,
    retriever: Callable[..., list[dict[str, Any]]] = retrieve,
) -> dict[str, Any]:
    if records is None:
        records = json.loads(EVAL_PATH.read_text(encoding="utf-8"))
    if not records:
        raise ValueError("The RAG evaluation set must not be empty")

    outcomes = []
    for record in records:
        hits = retriever(record["question"], k=3)
        expected_phrases = record["expected_phrases"]
        found = any(
            hit.get("source_document") == record["source_document"]
            and any(phrase.casefold() in str(hit.get("text", "")).casefold()
                    for phrase in expected_phrases)
            for hit in hits[:3]
        )
        outcomes.append({"question": record["question"], "hit": found})

    recall = sum(outcome["hit"] for outcome in outcomes) / len(outcomes)
    return {
        "recall_at_3": recall,
        "target": RECALL_AT_3_TARGET,
        "passed": recall >= RECALL_AT_3_TARGET,
        "question_count": len(outcomes),
        "results": outcomes,
    }


def main() -> int:
    report = evaluate_recall_at_3()
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
