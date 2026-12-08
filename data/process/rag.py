"""Preparación e indexación de la base de conocimiento de Brasaland."""

import os
import re
import uuid
from pathlib import Path
from collections import Counter

from openai import OpenAI
from qdrant_client import QdrantClient, models

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs" / "company-knowledge-base"
COLLECTION = "brasaland_knowledge"

DOCUMENTS = {
    "brasaland-loyalty-program.es.md": "loyalty-program",
    "brasaland-waste-protocol.es.md": "waste-protocol",
    "brasaland-menu-allergens.es.md": "menu-allergens",
    "brasaland-supplier-ordering.es.md": "supplier-ordering",
}


def get_llm_client():
    return OpenAI(
        api_key=os.environ["RAG_API_KEY"],
        base_url=os.environ["RAG_BASE_URL"],
        timeout=60.0,
    )


def get_qdrant_client():
    return QdrantClient(
        url=os.getenv("QDRANT_URL", "http://localhost:6333")
    )


def embed(text: str) -> list[float]:
    response = get_llm_client().embeddings.create(
        model=os.environ["RAG_EMBEDDING_MODEL"],
        input=text,
    )
    return response.data[0].embedding


def chunk_documents() -> list[dict]:
    chunks = []

    for filename, source in DOCUMENTS.items():
        path = DOCS / filename
        content = path.read_text(encoding="utf-8")
        section = source
        index = 0

        for block in re.split(r"\n\s*\n", content):
            block = block.strip()

            if not block:
                continue

            if block.startswith("#"):
                lines = block.splitlines()
                section = lines[0].lstrip("#").strip()
                block = "\n".join(lines[1:]).strip()

                if not block:
                    continue

            first_line = block.splitlines()[0]

            if first_line.endswith(":"):
                current_section = first_line.rstrip(":")
            else:
                current_section = section

            chunks.append({
                "company": "brasaland",
                "source_document": source,
                "section": current_section,
                "language": "es",
                "chunk_index": index,
                "text": block,
            })

            index += 1

        if index < 3:
            raise ValueError(f"{filename}: menos de 3 chunks")

    return chunks


def setup() -> int:
    chunks = chunk_documents()
    client = get_qdrant_client()

    points = []

    for chunk in chunks:
        vector = embed(chunk["text"])

        point_id = str(uuid.uuid5(
            uuid.NAMESPACE_URL,
            f"brasaland/{chunk['source_document']}/{chunk['chunk_index']}"
        ))

        points.append(models.PointStruct(
            id=point_id,
            vector=vector,
            payload=chunk,
        ))

    dimension = len(points[0].vector)

    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)

    client.create_collection(
        collection_name=COLLECTION,
        vectors_config=models.VectorParams(
            size=dimension,
            distance=models.Distance.COSINE,
        ),
    )

    client.upsert(
        collection_name=COLLECTION,
        points=points,
        wait=True,
    )

    counts = Counter(
        chunk["source_document"] for chunk in chunks
    )

    print("Coleccion:", COLLECTION)
    print("Dimension:", dimension)

    for source, count in counts.items():
        print(f"{source}: {count} chunks")

    print("Total indexado:", len(points))

    return len(points)


if __name__ == "__main__":
    setup()
