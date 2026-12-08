from types import SimpleNamespace
from uuid import uuid5

import pytest

from data.eval.evaluate_rag import evaluate_recall_at_3
from data.pipelines import rag
from data.process import rag as rag_process


def test_retrieve_filters_below_threshold_and_returns_payloads(monkeypatch):
    payload = {"source_document": "appointment-policy", "text": "No charge."}
    client = SimpleNamespace(query_points=lambda **_: SimpleNamespace(points=[
        SimpleNamespace(score=0.8, payload=payload),
        SimpleNamespace(score=0.2, payload={"text": "Unrelated"}),
    ]))
    monkeypatch.setattr(rag, "embed", lambda _: [0.1, 0.2])
    monkeypatch.setattr(rag, "_qdrant_client", lambda: client)

    result = rag.retrieve("cancel", k=2, min_score=0.5)

    assert result == [payload]
    assert not hasattr(result[0], "score")


def test_setup_chunks_all_documents_and_rebuilds_collection(tmp_path, monkeypatch):
    documents = {
        filename: "# Policy\n\n" + "\n\n".join(
            f"Section {index}:\n- Complete rule {index}." for index in range(3)
        )
        for filename in rag_process.SOURCE_IDS
    }
    for filename, content in documents.items():
        (tmp_path / filename).write_text(content, encoding="utf-8")

    monkeypatch.setattr(rag_process, "embed", lambda _: [0.1, 0.2, 0.3])
    state = {"deleted": False, "created": None, "points": []}
    client = SimpleNamespace(
        collection_exists=lambda _: True,
        delete_collection=lambda _: state.update(deleted=True),
        create_collection=lambda **kwargs: state.update(created=kwargs),
        upsert=lambda **kwargs: state.update(points=kwargs["points"]),
    )
    monkeypatch.setattr(rag_process, "_qdrant_client", lambda: client)

    count = rag_process.setup(tmp_path)

    assert count == 12
    assert state["deleted"]
    assert len(state["points"]) == 12
    assert state["points"][0].payload["company"] == "healthcore"
    assert state["points"][0].id == str(uuid5(
        rag_process.NAMESPACE_URL, "insurance-coverage:0"
    ))


def test_setup_rejects_documents_with_too_few_semantic_chunks(tmp_path):
    for filename in rag_process.SOURCE_IDS:
        (tmp_path / filename).write_text("# Policy\n\nOne paragraph.", encoding="utf-8")

    with pytest.raises(ValueError, match="at least three semantic chunks"):
        rag_process._load_chunks(tmp_path)


def test_query_returns_generation_output_not_retrieved_chunk(monkeypatch):
    chunk = {"text": "raw policy fragment"}
    monkeypatch.setattr(rag, "retrieve", lambda _: [chunk])
    monkeypatch.setattr(rag, "generate_answer",
                        lambda question, context: "Generated answer.")

    assert rag.query("What is the policy?") == "Generated answer."


def test_generate_answer_supplies_no_context_instead_of_skipping_generation(monkeypatch):
    calls = {}

    class FakeCompletions:
        def create(self, **kwargs):
            calls.update(kwargs)
            return SimpleNamespace(choices=[SimpleNamespace(
                message=SimpleNamespace(
                    content="There is not enough information.")
            )])

    monkeypatch.setenv("RAG_GENERATION_API_KEY", "test-key")
    monkeypatch.setenv("RAG_GENERATION_MODEL", "test-generation-model")
    monkeypatch.setattr(
        rag, "_generation_client", lambda *_: SimpleNamespace(
            chat=SimpleNamespace(completions=FakeCompletions())
        )
    )

    answer = rag.generate_answer("Unknown policy?", [])

    assert answer == "There is not enough information."
    assert "No relevant policy passages were retrieved." in calls["messages"][1]["content"]


def test_recall_eval_uses_top_three_and_covers_all_source_documents():
    import json
    from pathlib import Path

    evaluation_path = Path(__file__).resolve(
    ).parents[2] / "data" / "eval" / "test-queries.json"
    records = json.loads(evaluation_path.read_text(encoding="utf-8"))
    sources = {record["source_document"] for record in records}

    report = evaluate_recall_at_3(records, lambda question, *, k: [
        {"source_document": "appointment-policy",
            "text": "not the expected passage"},
        {"source_document": next(
            record["source_document"] for record in records
            if record["question"] == question
        ), "text": next(
            record["expected_phrases"][0] for record in records
            if record["question"] == question
        )},
    ][:k])

    assert len(records) >= 8
    assert sources == set(rag_process.SOURCE_IDS.values())
    assert report["recall_at_3"] == 1
