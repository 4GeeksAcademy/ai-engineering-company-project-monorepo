"""POST /knowledge/query (hito 24): el router delega en query() y solo devuelve {"answer": ...}.

query() se sustituye por un doble: aquí se prueba el contrato HTTP, no el RAG (eso está en
tests/pipelines/test_rag.py).
"""

import pytest

from data.pipelines import rag
from data.process.rag import RagConfigError


@pytest.fixture
def fake_query(monkeypatch):
    asked = []

    def fake(question):
        asked.append(question)
        return "La ventana estándar es de 30 días desde la entrega.\nFuente: Política de Devoluciones"

    monkeypatch.setattr(rag, "query", fake)
    return asked


def test_returns_only_the_generated_answer(client, fake_query):
    response = client.post("/knowledge/query", json={"question": "¿Cuál es la ventana de devolución estándar?"})
    assert response.status_code == 200
    assert response.json() == {"answer": "La ventana estándar es de 30 días desde la entrega.\nFuente: Política de Devoluciones"}
    assert fake_query == ["¿Cuál es la ventana de devolución estándar?"]


def test_requires_a_session(anon_client, fake_query):
    assert anon_client.post("/knowledge/query", json={"question": "¿SLA?"}).status_code == 401
    assert fake_query == []


@pytest.mark.parametrize("body", [{}, {"question": ""}, {"question": "x" * 1001}, {"pregunta": "¿SLA?"}])
def test_rejects_invalid_bodies(client, fake_query, body):
    assert client.post("/knowledge/query", json=body).status_code == 422
    assert fake_query == []


def test_blank_question_is_a_422(client, monkeypatch):
    monkeypatch.setattr(rag, "query", lambda q: (_ for _ in ()).throw(ValueError("La pregunta está vacía")))
    assert client.post("/knowledge/query", json={"question": "   "}).status_code == 422


@pytest.mark.parametrize("error, code", [
    (RagConfigError("Falta RAG_GENERATION_MODEL"), 503),
    (rag.RagGenerationError("timeout"), 502),
    (ConnectionError("Qdrant no responde"), 503),
])
def test_failures_are_errors_never_an_empty_answer(client, monkeypatch, error, code):
    def broken(question):
        raise error

    monkeypatch.setattr(rag, "query", broken)
    response = client.post("/knowledge/query", json={"question": "¿SLA en Black Friday?"})
    assert response.status_code == code
    assert "answer" not in response.json()
    assert "Qdrant no responde" not in response.text and "RAG_GENERATION_MODEL" not in response.text
