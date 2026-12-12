"""Eval de retrieval del asistente RAG (hito 24, CONTEXT-14 §4): Recall@3 y calibración de min_score.

    uv run python scripts/evaluate_rag_retrieval.py            # usa la colección ya indexada
    uv run python scripts/evaluate_rag_retrieval.py --reindex  # ejecuta setup() antes de medir

Necesita Qdrant levantado (docker compose up -d qdrant). No llama al LLM de generación: solo mide
la búsqueda.

Qué mide:

* Recall@3: para cada pregunta de data/eval/test-queries.json, ¿está el chunk correcto entre los 3
  primeros resultados de retrieve(k=3) con el min_score configurado? El chunk correcto es el del
  documento esperado cuyo texto contiene `expected_text`. El CONTEXT-14 pide >= 80%.
* Calibración: la puntuación del chunk correcto de cada pregunta y la mejor puntuación de las
  preguntas fuera de tema. Un buen umbral queda entre las dos: por encima de casi todas las
  preguntas fuera de tema y por debajo de todos los chunks correctos.

Escribe el resultado en data/eval/rag_retrieval_eval.json.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from data.pipelines.rag import retrieve  # noqa: E402
from data.process import rag as process  # noqa: E402

QUERIES_PATH = REPO_ROOT / "data" / "eval" / "test-queries.json"
OUT_PATH = REPO_ROOT / "data" / "eval" / "rag_retrieval_eval.json"
RECALL_K = 3
RECALL_TARGET = 0.80


def is_expected(hit: dict, item: dict) -> bool:
    return (hit.get("source_document") == item["expected_source_document"]
            and item["expected_text"] in hit.get("text", ""))


def evaluate(queries: dict, min_score: float) -> dict:
    rows = []
    for item in queries["queries"]:
        top = retrieve(item["question"], k=RECALL_K, min_score=min_score)
        # Sin umbral, para ver la puntuación del chunk correcto aunque quede por debajo.
        ranked = retrieve(item["question"], k=20, min_score=-1.0)
        expected = next(((rank, hit) for rank, hit in enumerate(ranked, 1) if is_expected(hit, item)), (None, None))
        rows.append({
            "id": item["id"],
            "question": item["question"],
            "hit_at_3": any(is_expected(hit, item) for hit in top),
            "expected_rank": expected[0],
            "expected_score": round(expected[1]["score"], 4) if expected[1] else None,
            "returned": len(top),
            "top_3": [f"{hit['source_document']}#{hit['chunk_index']} ({hit['score']:.3f})" for hit in top],
        })
    out_of_scope = []
    for question in queries.get("out_of_scope", []):
        best = retrieve(question, k=1, min_score=-1.0)
        out_of_scope.append({
            "question": question,
            "best_score": round(best[0]["score"], 4) if best else None,
            "best_chunk": f"{best[0]['source_document']}#{best[0]['chunk_index']}" if best else None,
            "returned_with_threshold": len(retrieve(question, k=RECALL_K, min_score=min_score)),
        })
    hits = sum(row["hit_at_3"] for row in rows)
    return {
        "min_score": min_score,
        "recall_at_3": hits / len(rows),
        "recall_target": RECALL_TARGET,
        "passed": hits / len(rows) >= RECALL_TARGET,
        "hits": hits,
        "total": len(rows),
        "lowest_expected_score": min(row["expected_score"] for row in rows if row["expected_score"] is not None),
        "highest_out_of_scope_score": max((row["best_score"] or 0) for row in out_of_scope) if out_of_scope else None,
        "queries": rows,
        "out_of_scope": out_of_scope,
    }


def main() -> None:
    from dotenv import load_dotenv

    load_dotenv(REPO_ROOT / ".env", override=False)
    process._utf8_console()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reindex", action="store_true", help="ejecuta setup() antes de medir")
    parser.add_argument("--min-score", type=float, default=None, help="umbral a probar (por defecto, el configurado)")
    args = parser.parse_args()

    settings = process.get_settings()
    if args.reindex:
        process.setup()
    min_score = settings.min_score if args.min_score is None else args.min_score
    report = evaluate(json.loads(QUERIES_PATH.read_text(encoding="utf-8")), min_score)
    report["embeddings"] = f"{settings.embeddings_provider}:{settings.embedding_model}"
    OUT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    for row in report["queries"]:
        mark = "OK " if row["hit_at_3"] else "NO "
        print(f"{mark} {row['id']:<22} correcto en #{row['expected_rank']} ({row['expected_score']})  top3={row['top_3']}")
    print()
    for row in report["out_of_scope"]:
        print(f"fuera de tema  {row['best_score']}  {row['best_chunk']}  devueltos={row['returned_with_threshold']}  {row['question']}")
    print(f"\nEmbeddings: {report['embeddings']} · min_score={min_score}")
    print(f"Peor chunk correcto: {report['lowest_expected_score']} · mejor fuera de tema: {report['highest_out_of_scope_score']}")
    print(f"Recall@3 = {report['hits']}/{report['total']} = {report['recall_at_3']:.0%} "
          f"({'cumple' if report['passed'] else 'NO cumple'} el {RECALL_TARGET:.0%} del CONTEXT-14)")
    print(f"Resultado en {OUT_PATH.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
