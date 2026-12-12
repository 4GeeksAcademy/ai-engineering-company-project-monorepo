"""Tests del asistente RAG (hito 24): chunking, indexación, retrieve(), generate_answer() y query().

Ningún test usa un Qdrant ni un LLM reales:
- Qdrant: `QdrantClient(":memory:")`, el modo local del propio SDK (en memoria del proceso).
- Embeddings: vectores fijos o un embedder de juguete determinista.
- LLM: un doble con la misma forma que el cliente de OpenAI (`llm.chat.completions.create`).

    uv run python -m pytest tests/pipelines/test_rag.py
"""

import re
from types import SimpleNamespace

import pytest
from qdrant_client import QdrantClient, models

from data.pipelines import rag as pipeline
from data.process import rag as process

PROCESS_FIELDS = {"company", "source_document", "section", "language", "chunk_index", "text"}


# ---------------------------------------------------------------------------
# Dobles
# ---------------------------------------------------------------------------

def toy_embed(text: str) -> list[float]:
    """Embedder de juguete: cuenta letras (a-z). Determinista y sin modelos."""
    plain = text.lower()
    return [float(plain.count(letter)) + 0.01 for letter in "abcdefghijklmnopqrstuvwxyz"]


class FakeLLM:
    """Imita `OpenAI().chat.completions.create` y guarda lo que recibió."""

    def __init__(self, answer="Respuesta del modelo.", error=None):
        self.answer, self.error, self.calls = answer, error, []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        message = SimpleNamespace(content=self.answer)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


@pytest.fixture
def rag_env(monkeypatch):
    monkeypatch.setenv("RAG_EMBEDDINGS_PROVIDER", "fastembed")
    monkeypatch.setenv("RAG_EMBEDDING_MODEL", "")
    monkeypatch.setenv("RAG_GENERATION_MODEL", "modelo-de-chat")
    monkeypatch.setenv("RAG_MIN_SCORE", "")


@pytest.fixture
def chunks():
    return process.load_chunks()


def collection_with(points: list[tuple[list[float], dict]]) -> QdrantClient:
    """Qdrant en memoria con la colección del briefing y los puntos dados (vector, payload)."""
    client = QdrantClient(":memory:")
    client.create_collection(process.COLLECTION_NAME,
                             vectors_config=models.VectorParams(size=3, distance=models.Distance.COSINE))
    client.upsert(process.COLLECTION_NAME, points=[
        models.PointStruct(id=index, vector=vector, payload=payload)
        for index, (vector, payload) in enumerate(points, start=1)
    ])
    return client


# Con la pregunta [1, 0, 0], el coseno de cada punto es exactamente su primera coordenada.
QUERY_VECTOR = [1.0, 0.0, 0.0]
POINTS = [
    ([1.0, 0.0, 0.0], {"source_document": "returns-policy", "chunk_index": 1, "text": "Ventana: 30 días.", "section": "s"}),
    ([0.8, 0.6, 0.0], {"source_document": "sla-delivery", "chunk_index": 0, "text": "Estándar: 3 a 5 días.", "section": "s"}),
    ([0.3, 0.0, 0.954], {"source_document": "storage-pricing", "chunk_index": 0, "text": "18 USD/m³.", "section": "s"}),
    ([0.0, 1.0, 0.0], {"source_document": "carrier-coverage", "chunk_index": 1, "text": "SEUR en Aragón.", "section": "s"}),
]


# ---------------------------------------------------------------------------
# setup(): preparar los datos
# ---------------------------------------------------------------------------

def test_every_source_document_produces_at_least_three_chunks(chunks):
    per_document = {name: sum(c.source_document == name for c in chunks) for name in process.SOURCE_DOCUMENTS.values()}
    assert set(per_document) == {"sla-delivery", "returns-policy", "carrier-coverage", "storage-pricing"}
    assert all(count >= 3 for count in per_document.values()), per_document


def test_payload_has_the_briefing_fields_and_values(chunks):
    for chunk in chunks:
        payload = chunk.payload()
        assert PROCESS_FIELDS <= payload.keys()
        assert payload["company"] == "trackflow"
        assert payload["language"] == "es"
        assert payload["section"].startswith(payload["document_title"] + " > ")
        assert payload["text"]
    assert process.COLLECTION_NAME == "trackflow_knowledge"


def test_chunk_index_counts_from_zero_within_each_document(chunks):
    for name in process.SOURCE_DOCUMENTS.values():
        assert [c.chunk_index for c in chunks if c.source_document == name] == list(range(
            sum(c.source_document == name for c in chunks)))


def test_chunks_cover_the_documents_without_losing_or_repeating_words(chunks):
    words = lambda text: re.findall(r"\w+", text)  # noqa: E731
    for filename, name in process.SOURCE_DOCUMENTS.items():
        source = (process.KNOWLEDGE_BASE_DIR / filename).read_text(encoding="utf-8")
        body = source.split("\n", 1)[1]                      # sin el título
        joined = " ".join(c.text for c in chunks if c.source_document == name)
        assert words(joined) == words(body), name


def test_no_chunk_cuts_a_sentence_in_half(chunks):
    for chunk in chunks:
        assert chunk.text.rstrip().endswith((".", ")")), chunk.text[-60:]
        assert chunk.text[0].isupper() or chunk.text[0].isdigit(), chunk.text[:60]


def test_a_paragraph_that_announces_a_list_stays_with_its_list(chunks):
    process_chunk = next(c for c in chunks if "funciona así:" in c.text)
    assert "1. El cliente final" in process_chunk.text and "3. El producto llega" in process_chunk.text
    services_chunk = next(c for c in chunks if "tipo de servicio contratado" in c.text)
    assert all(kind in services_chunk.text for kind in ("Envío estándar", "Envío express", "Envío internacional"))


def test_wrapped_markdown_lines_are_joined_but_list_items_are_not(chunks):
    spain = next(c for c in chunks if c.text.startswith("España (Zaragoza)"))
    assert "- SEUR: mejor cobertura en zonas rurales de Aragón." in spain.text.splitlines()
    assert len(spain.text.splitlines()) == 4                 # la frase de cabecera + 3 viñetas


def test_point_ids_are_deterministic_and_unique(chunks):
    again = process.load_chunks()
    assert [c.point_id for c in chunks] == [c.point_id for c in again]
    assert len({c.point_id for c in chunks}) == len(chunks)


def test_a_document_with_too_few_chunks_is_rejected(tmp_path):
    for filename in process.SOURCE_DOCUMENTS:
        (tmp_path / filename).write_text("# Título\n\nUn solo párrafo.\n", encoding="utf-8")
    with pytest.raises(ValueError, match="al menos 3"):
        process.load_chunks(tmp_path)


def test_missing_source_documents_are_reported(tmp_path):
    with pytest.raises(FileNotFoundError, match="trackflow-sla-delivery.es.md"):
        process.load_chunks(tmp_path)


# ---------------------------------------------------------------------------
# setup(): guardar los vectores
# ---------------------------------------------------------------------------

def test_setup_indexes_every_chunk_with_its_payload():
    client = QdrantClient(":memory:")
    total = process.setup(client=client, embed_fn=toy_embed)
    assert total == len(process.load_chunks())
    assert client.count(process.COLLECTION_NAME).count == total
    point = client.scroll(process.COLLECTION_NAME, limit=1, with_payload=True)[0][0]
    assert PROCESS_FIELDS <= point.payload.keys()


def test_setup_is_idempotent():
    client = QdrantClient(":memory:")
    first = process.setup(client=client, embed_fn=toy_embed)
    process.setup(client=client, embed_fn=toy_embed)
    assert client.count(process.COLLECTION_NAME).count == first


def test_collection_uses_cosine_and_the_dimension_of_the_embedder():
    client = QdrantClient(":memory:")
    process.setup(client=client, embed_fn=toy_embed)
    params = client.get_collection(process.COLLECTION_NAME).config.params.vectors
    assert params.size == 26 and params.distance == models.Distance.COSINE


def test_indexing_embeds_the_title_and_the_chunk_text(chunks):
    seen = []
    process.index_chunks(chunks[:1], client=QdrantClient(":memory:"), embed_fn=lambda t: seen.append(t) or [1.0, 0.0])
    assert seen == [f"{chunks[0].document_title}\n{chunks[0].text}"]


# ---------------------------------------------------------------------------
# Configuración y embed()
# ---------------------------------------------------------------------------

def test_embedding_and_generation_models_must_be_different(monkeypatch):
    monkeypatch.setenv("RAG_EMBEDDINGS_PROVIDER", "openai")
    monkeypatch.setenv("RAG_EMBEDDING_MODEL", "mismo-modelo")
    monkeypatch.setenv("RAG_GENERATION_MODEL", "mismo-modelo")
    with pytest.raises(process.RagConfigError, match="mismo modelo"):
        process.get_settings()


def test_min_score_defaults_per_provider_and_can_be_overridden(monkeypatch, rag_env):
    assert process.get_settings().min_score == process.DEFAULT_MIN_SCORE["fastembed"]
    monkeypatch.setenv("RAG_MIN_SCORE", "0.6")
    assert process.get_settings().min_score == 0.6


def test_embed_with_the_api_uses_the_embedding_model_not_the_generation_model(monkeypatch):
    monkeypatch.setenv("RAG_EMBEDDINGS_PROVIDER", "openai")
    monkeypatch.setenv("RAG_EMBEDDING_MODEL", "modelo-de-embeddings")
    monkeypatch.setenv("RAG_GENERATION_MODEL", "modelo-de-chat")
    calls = []

    def create(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(data=[SimpleNamespace(embedding=[0.1, 0.2])])

    fake = SimpleNamespace(embeddings=SimpleNamespace(create=create))
    monkeypatch.setattr(process, "get_openai_client", lambda: fake)
    assert process.embed("  ¿Ventana   de devolución?  ") == [0.1, 0.2]
    assert calls == [{"model": "modelo-de-embeddings", "input": "¿Ventana de devolución?"}]


def test_embed_rejects_empty_text():
    with pytest.raises(ValueError):
        process.embed("   ")


# ---------------------------------------------------------------------------
# retrieve()
# ---------------------------------------------------------------------------

def test_retrieve_excludes_results_below_min_score(rag_env):
    hits = pipeline.retrieve("pregunta", k=5, min_score=0.5,
                             client=collection_with(POINTS), embed_fn=lambda _: QUERY_VECTOR)
    assert [h["source_document"] for h in hits] == ["returns-policy", "sla-delivery"]
    assert all(h["score"] >= 0.5 for h in hits)


def test_retrieve_can_return_fewer_than_k(rag_env):
    hits = pipeline.retrieve("pregunta", k=4, min_score=0.9,
                             client=collection_with(POINTS), embed_fn=lambda _: QUERY_VECTOR)
    assert len(hits) == 1


def test_retrieve_returns_nothing_when_no_chunk_reaches_the_threshold(rag_env):
    hits = pipeline.retrieve("receta de paella", k=5, min_score=0.99,
                             client=collection_with(POINTS[1:]), embed_fn=lambda _: QUERY_VECTOR)
    assert hits == []


def test_retrieve_never_returns_more_than_k(rag_env):
    hits = pipeline.retrieve("pregunta", k=2, min_score=0.0,
                             client=collection_with(POINTS), embed_fn=lambda _: QUERY_VECTOR)
    assert len(hits) == 2


def test_retrieve_returns_plain_payload_dicts_ordered_by_score(rag_env):
    hits = pipeline.retrieve("pregunta", k=5, min_score=0.0,
                             client=collection_with(POINTS), embed_fn=lambda _: QUERY_VECTOR)
    assert all(type(h) is dict for h in hits)
    assert {"source_document", "chunk_index", "text", "section", "score"} <= hits[0].keys()
    assert [h["score"] for h in hits] == sorted((h["score"] for h in hits), reverse=True)


def test_retrieve_embeds_the_question_with_the_given_embed_function(rag_env):
    seen = []
    pipeline.retrieve("¿Ventana de devolución?", min_score=0.0, client=collection_with(POINTS),
                      embed_fn=lambda text: seen.append(text) or QUERY_VECTOR)
    assert seen == ["¿Ventana de devolución?"]


def test_retrieve_uses_the_configured_threshold_by_default(monkeypatch, rag_env):
    monkeypatch.setenv("RAG_MIN_SCORE", "0.7")
    hits = pipeline.retrieve("pregunta", client=collection_with(POINTS), embed_fn=lambda _: QUERY_VECTOR)
    assert [h["source_document"] for h in hits] == ["returns-policy", "sla-delivery"]


def test_retrieve_rejects_k_below_one(rag_env):
    with pytest.raises(ValueError):
        pipeline.retrieve("pregunta", k=0, client=collection_with(POINTS), embed_fn=lambda _: QUERY_VECTOR)


def test_retrieve_finds_the_right_document_end_to_end_in_memory(rag_env):
    client = QdrantClient(":memory:")
    process.setup(client=client, embed_fn=toy_embed)
    hits = pipeline.retrieve("SEUR: mejor cobertura en zonas rurales de Aragón", k=1, min_score=0.0,
                             client=client, embed_fn=toy_embed)
    assert hits[0]["source_document"] == "carrier-coverage"


# ---------------------------------------------------------------------------
# generate_answer() y el prompt
# ---------------------------------------------------------------------------

CONTEXT = [{"source_document": "returns-policy", "document_title": "Política de Devoluciones",
            "section": "Política de Devoluciones > Ventana de devolución estándar", "chunk_index": 1,
            "text": "Ventana de devolución estándar: 30 días desde la entrega.", "score": 0.57}]


def test_generate_answer_returns_the_model_output(rag_env):
    llm = FakeLLM(answer="  La ventana estándar es de 30 días desde la entrega.\nFuente: Política de Devoluciones  ")
    answer = pipeline.generate_answer("¿Ventana de devolución?", CONTEXT, llm=llm)
    assert answer == "La ventana estándar es de 30 días desde la entrega.\nFuente: Política de Devoluciones"


def test_generate_answer_uses_the_generation_model_and_sends_the_context(rag_env):
    llm = FakeLLM()
    pipeline.generate_answer("¿Ventana de devolución?", CONTEXT, llm=llm)
    call = llm.calls[0]
    assert call["model"] == "modelo-de-chat"
    system, user = call["messages"]
    assert system["role"] == "system" and user["role"] == "user"
    assert CONTEXT[0]["text"] in user["content"] and "¿Ventana de devolución?" in user["content"]
    assert "Política de Devoluciones (returns-policy)" in user["content"]


def test_generate_answer_still_asks_the_model_when_there_is_no_context(rag_env):
    llm = FakeLLM(answer="No tengo esa información en la base de conocimiento de TrackFlow.")
    answer = pipeline.generate_answer("¿Receta de paella?", [], llm=llm)
    assert answer.startswith("No tengo esa información")
    assert pipeline.EMPTY_CONTEXT in llm.calls[0]["messages"][1]["content"]


def test_system_prompt_sets_the_briefing_voice_and_business_rules():
    prompt = pipeline.SYSTEM_PROMPT
    for required in ("account managers", "Miguel Torres", "vendedor", "SOLO la información del CONTEXTO",
                     "Black Friday", "Rebajas de enero", "nunca las describas como automáticas",
                     "No tengo esa información"):
        assert required in prompt, required


def test_generate_answer_requires_a_generation_model(monkeypatch, rag_env):
    monkeypatch.setenv("RAG_GENERATION_MODEL", "")
    with pytest.raises(process.RagConfigError, match="RAG_GENERATION_MODEL"):
        pipeline.generate_answer("pregunta", CONTEXT, llm=FakeLLM())


def test_generate_answer_wraps_model_errors(rag_env):
    with pytest.raises(pipeline.RagGenerationError, match="TimeoutError"):
        pipeline.generate_answer("pregunta", CONTEXT, llm=FakeLLM(error=TimeoutError("lento")))


def test_generate_answer_rejects_an_empty_model_answer(rag_env):
    with pytest.raises(pipeline.RagGenerationError, match="vacía"):
        pipeline.generate_answer("pregunta", CONTEXT, llm=FakeLLM(answer="   "))


# ---------------------------------------------------------------------------
# query()
# ---------------------------------------------------------------------------

def test_query_is_retrieve_plus_generate_answer(monkeypatch):
    calls = []
    monkeypatch.setattr(pipeline, "retrieve", lambda q: calls.append(("retrieve", q)) or CONTEXT)
    monkeypatch.setattr(pipeline, "generate_answer",
                        lambda q, ctx: calls.append(("generate", q, ctx)) or "respuesta generada")
    assert pipeline.query("  ¿Ventana de devolución?  ") == "respuesta generada"
    assert calls == [("retrieve", "¿Ventana de devolución?"), ("generate", "¿Ventana de devolución?", CONTEXT)]


def test_query_returns_the_model_output_not_the_raw_chunks(monkeypatch, rag_env):
    llm = FakeLLM(answer="Son 30 días desde la entrega, salvo que la marca tenga otra ventana en su contrato.")
    monkeypatch.setattr(pipeline, "retrieve", lambda q: CONTEXT)
    monkeypatch.setattr(pipeline, "get_openai_client", lambda: llm)
    answer = pipeline.query("¿Ventana de devolución?")
    assert answer == llm.answer
    assert CONTEXT[0]["text"] not in answer and "0.57" not in answer
    assert len(llm.calls) == 1


def test_query_without_relevant_chunks_lets_the_model_answer_honestly(monkeypatch, rag_env):
    llm = FakeLLM(answer="No tengo esa información en la base de conocimiento de TrackFlow.")
    monkeypatch.setattr(pipeline, "retrieve", lambda q: [])
    monkeypatch.setattr(pipeline, "get_openai_client", lambda: llm)
    assert pipeline.query("¿Quién ganó el mundial?") == llm.answer
    assert pipeline.EMPTY_CONTEXT in llm.calls[0]["messages"][1]["content"]


@pytest.mark.parametrize("question", ["", "   ", "x" * (pipeline.MAX_QUESTION_CHARS + 1)])
def test_query_rejects_empty_or_huge_questions(question):
    with pytest.raises(ValueError):
        pipeline.query(question)
