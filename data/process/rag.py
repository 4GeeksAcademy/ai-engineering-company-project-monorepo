"""Semantic chunking, embeddings, and Qdrant indexing for HealthCore policies."""

from __future__ import annotations

import os
import re
from functools import lru_cache
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

CORPUS_DIR = Path(__file__).resolve(
).parents[2] / "docs" / "company-knowledge-base"
COLLECTION_NAME = "healthcore_knowledge"
SOURCE_IDS = {
    "healthcore-insurance-coverage.en.md": "insurance-coverage",
    "healthcore-appointment-policy.en.md": "appointment-policy",
    "healthcore-referral-process.en.md": "referral-process",
    "healthcore-new-patient-checklist.en.md": "new-patient-checklist",
}


class RAGConfigurationError(RuntimeError):
    """Raised when a required RAG model or service setting is unavailable."""


def _required_setting(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RAGConfigurationError(
            f"{name} is required for the knowledge base")
    return value


@lru_cache(maxsize=4)
def _embedding_client(api_key: str, base_url: str | None):
    from openai import OpenAI

    return OpenAI(api_key=api_key, base_url=base_url or None)


def embed(text: str) -> list[float]:
    """Embed text with the dedicated embedding model, never the chat model."""
    client = _embedding_client(
        _required_setting("RAG_EMBEDDING_API_KEY"),
        os.getenv("RAG_EMBEDDING_BASE_URL") or None,
    )
    response = client.embeddings.create(
        model=_required_setting("RAG_EMBEDDING_MODEL"), input=text
    )
    vector = [float(value) for value in response.data[0].embedding]
    if not vector:
        raise RAGConfigurationError(
            "The embedding model returned an empty vector")
    return vector


def _qdrant_client():
    from qdrant_client import QdrantClient

    return QdrantClient(url=os.getenv("RAG_QDRANT_URL", "http://localhost:6333"))


def _semantic_units(markdown: str) -> list[tuple[str, str]]:
    """Keep headings and complete paragraph/list items together as retrieval units."""
    units: list[tuple[str, str]] = []
    section = "General"
    buffer: list[str] = []
    is_list_item = False

    def flush() -> None:
        nonlocal buffer, is_list_item
        text = " ".join(part.strip() for part in buffer).strip()
        if text:
            units.append((section, text))
        buffer = []
        is_list_item = False

    for raw_line in markdown.splitlines():
        line = raw_line.strip()
        if not line:
            flush()
            continue
        heading = re.match(r"^#{1,6}\s+(.+)$", line)
        if heading:
            flush()
            section = heading.group(1).strip()
            continue
        if line.endswith(":") and not line.startswith(("-", "*")):
            flush()
            section = line[:-1].strip()
            continue
        if re.match(r"^(?:[-*+]\s+|\d+[.)]\s+)", line):
            flush()
            buffer = [re.sub(r"^(?:[-*+]\s+|\d+[.)]\s+)", "", line)]
            is_list_item = True
            continue
        if is_list_item and raw_line[:1].isspace():
            buffer.append(line)
            continue
        if buffer:
            buffer.append(line)
        else:
            buffer = [line]
    flush()
    return units


def _load_chunks(corpus_dir: Path = CORPUS_DIR) -> list[dict[str, object]]:
    chunks: list[dict[str, object]] = []
    for filename, source_document in SOURCE_IDS.items():
        path = corpus_dir / filename
        if not path.is_file():
            raise FileNotFoundError(
                f"Required knowledge document is missing: {path}")
        units = _semantic_units(path.read_text(encoding="utf-8"))
        if len(units) < 3:
            raise ValueError(
                f"{filename} must produce at least three semantic chunks")
        for chunk_index, (section, body) in enumerate(units):
            chunks.append({
                "company": "healthcore",
                "source_document": source_document,
                "section": section,
                "language": "en",
                "chunk_index": chunk_index,
                "text": f"{section}: {body}",
            })
    return chunks


def setup(
    corpus_dir: Path = CORPUS_DIR,
    collection_name: str = COLLECTION_NAME,
) -> int:
    """Rebuild the development collection from the four complete policy documents."""
    from qdrant_client.http.models import Distance, PointStruct, VectorParams

    chunks = _load_chunks(Path(corpus_dir))
    vectors = [embed(str(chunk["text"])) for chunk in chunks]
    dimensions = {len(vector) for vector in vectors}
    if len(dimensions) != 1:
        raise ValueError("Embedding vectors must all have the same dimension")

    client = _qdrant_client()
    if client.collection_exists(collection_name):
        client.delete_collection(collection_name)
    client.create_collection(
        collection_name=collection_name,
        vectors_config=VectorParams(
            size=dimensions.pop(), distance=Distance.COSINE),
    )
    points = [
        PointStruct(
            id=str(
                uuid5(NAMESPACE_URL, f"{chunk['source_document']}:{chunk['chunk_index']}")),
            vector=vector,
            payload=chunk,
        )
        for chunk, vector in zip(chunks, vectors, strict=True)
    ]
    client.upsert(collection_name=collection_name, points=points, wait=True)
    return len(points)
