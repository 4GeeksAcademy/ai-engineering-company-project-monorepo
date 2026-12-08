import json
import os
from pathlib import Path

from data.pipelines.rag import retrieve
from data.process.rag import chunk_documents

path = Path(__file__).with_name("test-queries.json")
questions = json.loads(path.read_text(encoding="utf-8"))

chunks = {
    (c["source_document"], c["chunk_index"]): c["text"]
    for c in chunk_documents()
}

hits = 0
results = []
threshold = float(os.getenv("RAG_MIN_SCORE", "0.45"))

for item in questions:
    key = (item["source_document"], item["chunk_index"])

    assert item["expected"].lower() in chunks[key].lower(), (
        f"Referencia incorrecta: {item['question']}"
    )

    context = retrieve(
        item["question"],
        k=3,
        min_score=threshold,
    )

    correct = any(
        c["source_document"] == item["source_document"]
        and c["chunk_index"] == item["chunk_index"]
        for c in context
    )

    hits += int(correct)

    results.append({
        "question": item["question"],
        "hit": correct,
    })

    print("OK" if correct else "FAIL", item["question"])

recall = hits / len(questions)

report = {
    "questions": len(questions),
    "hits": hits,
    "recall_at_3": recall,
    "min_score": threshold,
    "results": results,
}

output = path.with_name("rag-eval-results.json")
output.write_text(
    json.dumps(report, indent=2, ensure_ascii=False),
    encoding="utf-8",
)

print(f"\nAciertos: {hits}/{len(questions)}")
print(f"Recall@3: {recall:.2%}")
print("OBJETIVO CUMPLIDO" if recall >= 0.80 else "REQUIERE AJUSTES")
