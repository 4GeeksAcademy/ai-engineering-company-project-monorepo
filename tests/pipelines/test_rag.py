from types import SimpleNamespace
from unittest.mock import patch

from data.pipelines.rag import (
    retrieve,
    query,
    generate_answer,
    NO_CONTEXT,
)


@patch("data.pipelines.rag.get_qdrant_client")
@patch("data.pipelines.rag.embed")
def test_retrieve_filters_low_scores(mock_embed, mock_client):
    mock_embed.return_value = [0.1, 0.2]

    mock_client.return_value.query_points.return_value = (
        SimpleNamespace(points=[
            SimpleNamespace(
                score=0.90,
                payload={"text": "Programa de puntos"},
            ),
            SimpleNamespace(
                score=0.20,
                payload={"text": "Irrelevante"},
            ),
        ])
    )

    result = retrieve("Puntos", k=5, min_score=0.45)

    assert len(result) == 1
    assert result[0]["text"] == "Programa de puntos"


@patch("data.pipelines.rag.get_qdrant_client")
@patch("data.pipelines.rag.embed")
def test_retrieve_empty(mock_embed, mock_client):
    mock_embed.return_value = [0.1, 0.2]

    mock_client.return_value.query_points.return_value = (
        SimpleNamespace(points=[])
    )

    assert retrieve(
        "Pregunta desconocida",
        k=5,
        min_score=0.45,
    ) == []


@patch("data.pipelines.rag.get_llm_client")
@patch("data.pipelines.rag.retrieve")
def test_query_returns_generated_answer(
    mock_retrieve, mock_llm, monkeypatch
):
    monkeypatch.setenv("RAG_GENERATION_MODEL", "test-model")

    mock_retrieve.return_value = [
        {"text": "El nivel Oro requiere 50 puntos"}
    ]

    mock_llm.return_value.chat.completions.create.return_value = (
        SimpleNamespace(choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content="Necesitas 50 puntos."
                )
            )
        ])
    )

    assert query("Nivel Oro") == "Necesitas 50 puntos."

    mock_llm.return_value.chat.completions.create.assert_called_once()


@patch("data.pipelines.rag.get_llm_client")
@patch("data.pipelines.rag.retrieve")
def test_query_without_context(mock_retrieve, mock_llm):
    mock_retrieve.return_value = []

    assert query("Pregunta desconocida") == NO_CONTEXT
    mock_llm.assert_not_called()


@patch("data.pipelines.rag.get_llm_client")
def test_reject_invented_numbers(mock_llm, monkeypatch):
    monkeypatch.setenv("RAG_GENERATION_MODEL", "test-model")

    mock_llm.return_value.chat.completions.create.return_value = (
        SimpleNamespace(choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content="Necesitas 999 puntos."
                )
            )
        ])
    )

    result = generate_answer(
        "Nivel Oro",
        [{"text": "El nivel Oro requiere 50 puntos"}],
    )

    assert result == NO_CONTEXT
