"""Retrieval and grounded answer generation for the HealthCore knowledge base."""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Any

from data.process.rag import (
    COLLECTION_NAME,
    RAGConfigurationError,
    _required_setting,
    _qdrant_client,
    embed,
    setup,
)

DEFAULT_MIN_SCORE = 0.35


@lru_cache(maxsize=4)
def _generation_client(api_key: str, base_url: str | None):
    from openai import OpenAI

    return OpenAI(api_key=api_key, base_url=base_url or None)


def retrieve(
    query: str,
    *,
    k: int = 5,
    min_score: float = DEFAULT_MIN_SCORE,
) -> list[dict[str, Any]]:
    """Return only payloads whose Qdrant cosine score clears the configured floor."""
    if k < 1:
        raise ValueError("k must be at least 1")
    if not -1 <= min_score <= 1:
        raise ValueError(
            "min_score must be between -1 and 1 for cosine similarity")
    response = _qdrant_client().query_points(
        collection_name=COLLECTION_NAME,
        query=embed(query),
        limit=k,
        with_payload=True,
    )
    return [
        dict(point.payload)
        for point in response.points
        if point.payload is not None and point.score >= min_score
    ]


def generate_answer(question: str, context: list[dict[str, Any]]) -> str:
    """Generate a coordinator-facing response using only retrieved policy context."""
    client = _generation_client(
        _required_setting("RAG_GENERATION_API_KEY"),
        os.getenv("RAG_GENERATION_BASE_URL") or None,
    )
    context_text = "\n\n".join(
        f"Source: {item.get('source_document', 'unknown')} | "
        f"Section: {item.get('section', 'unknown')}\n{item.get('text', '')}"
        for item in context
    ) or "No relevant policy passages were retrieved."
    response = client.chat.completions.create(
        model=_required_setting("RAG_GENERATION_MODEL"),
        messages=[
            {
                "role": "system",
                "content": (
                    "You assist HealthCore patient coordinators at the front desk. "
                    "Be clear, empathetic, concise, and never invent coverage, fees, "
                    "or timelines. Answer only from the supplied policy excerpts. "
                    "If the excerpts do not answer the question, say there is not "
                    "enough information and direct the coordinator to verify with "
                    "the appropriate HealthCore team. For insurance questions with "
                    "no country specified, distinguish the United States from the "
                    "United Kingdom. If an insurer is not listed, say coverage must "
                    "be verified with Billing. Never apply no-show fees to Medicare "
                    "or Medicaid patients. The 11-day referral figure is an average, "
                    "not a service commitment. Include a short source reference in "
                    "your answer when context is available. Do not ask for or include "
                    "patient-identifying details."
                ),
            },
            {
                "role": "user",
                "content": f"Policy excerpts:\n{context_text}\n\nQuestion: {question}",
            },
        ],
    )
    answer = response.choices[0].message.content
    if not answer or not answer.strip():
        raise RAGConfigurationError(
            "The generation model returned an empty answer")
    return answer.strip()


def query(question: str) -> str:
    """Compose retrieval and model generation; never return retrieved text directly."""
    return generate_answer(question, retrieve(question))
