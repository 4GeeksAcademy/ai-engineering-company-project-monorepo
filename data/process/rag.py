"""Preparación de datos e indexación del asistente RAG de TrackFlow (hito 24, CONTEXT-14).

    uv run python -m data.process.rag            # indexa docs/company-knowledge-base/ en Qdrant
    uv run python -m data.process.rag --dry-run  # solo muestra los chunks, sin embeber ni guardar

Este módulo cubre la mitad «offline» del RAG: lo que se hace UNA vez (o cada vez que cambian los
documentos), antes de que nadie pregunte nada. Cada responsabilidad vive en su propia función,
para poder cambiar una pieza sin tocar las demás:

    load_chunks()   preparar los datos: leer los .md y partirlos en chunks con sus metadatos
    embed()         convertir UN texto en un vector (la usan también las consultas)
    index_chunks()  guardar los vectores: recrear la colección de Qdrant e insertar los puntos
    setup()         el punto de entrada: load_chunks() + index_chunks()

La mitad «online» (buscar y generar la respuesta) está en data/pipelines/rag.py.

Decisiones (detalle y porqués en docs/rag/rag-design.md):

* Chunking por bloque semántico: un párrafo, o un párrafo que introduce una lista junto con esa
  lista. Los documentos son cortos (~1 000 caracteres) y tienen un único título, así que trocear
  por encabezados daría un chunk por documento, y el briefing pide al menos 3.
* Idempotencia: «limpiar y recargar». setup() borra la colección y la vuelve a crear, así que
  ejecutarlo dos veces deja exactamente los mismos puntos. Los IDs además son deterministas
  (uuid5 de documento + índice), para que un chunk tenga siempre el mismo ID.
* Dos modelos distintos: embed() usa un modelo de embeddings dedicado; la generación usa otro
  (RAG_GENERATION_MODEL). get_settings() se niega a arrancar si alguien pone el mismo ID.
"""

from __future__ import annotations

import argparse
import logging
import os
import re
import uuid
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Callable

logger = logging.getLogger("rag.process")

REPO_ROOT = Path(__file__).resolve().parents[2]

# Valores del CONTEXT-14: deben coincidir con el briefing.
COMPANY = "trackflow"
COLLECTION_NAME = "trackflow_knowledge"
KNOWLEDGE_BASE_DIR = REPO_ROOT / "docs" / "company-knowledge-base"
# Nombre de archivo → `source_document` del payload (CONTEXT-14 §3).
SOURCE_DOCUMENTS = {
    "trackflow-sla-delivery.es.md": "sla-delivery",
    "trackflow-returns-policy.es.md": "returns-policy",
    "trackflow-carrier-coverage.es.md": "carrier-coverage",
    "trackflow-storage-pricing.es.md": "storage-pricing",
}
MIN_CHUNKS_PER_DOCUMENT = 3     # CONTEXT-14 §5

DEFAULT_FASTEMBED_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
# Umbral de similitud coseno calibrado para cada proveedor (ver docs/rag/rag-design.md §4).
DEFAULT_MIN_SCORE = {"fastembed": 0.45, "openai": 0.41}

EmbedFn = Callable[[str], list[float]]


class RagConfigError(RuntimeError):
    """Falta configuración (modelo, clave, URL) o es incoherente. El mensaje dice qué variable revisar."""


# ---------------------------------------------------------------------------
# Configuración
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RagSettings:
    qdrant_url: str
    embeddings_provider: str        # "fastembed" (local) u "openai" (API compatible: 4Geeks)
    embedding_model: str
    generation_model: str
    llm_base_url: str
    llm_api_key: str
    min_score: float


def get_settings() -> RagSettings:
    """Lee la configuración del entorno (.env) en cada llamada, para que los tests puedan cambiarla."""
    provider = os.getenv("RAG_EMBEDDINGS_PROVIDER", "fastembed").strip().lower() or "fastembed"
    if provider not in DEFAULT_MIN_SCORE:
        raise RagConfigError(f"RAG_EMBEDDINGS_PROVIDER debe ser 'fastembed' u 'openai', no {provider!r}")
    embedding_model = os.getenv("RAG_EMBEDDING_MODEL", "").strip()
    if not embedding_model and provider == "fastembed":
        embedding_model = DEFAULT_FASTEMBED_MODEL
    generation_model = os.getenv("RAG_GENERATION_MODEL", "").strip()
    if embedding_model and embedding_model == generation_model:
        raise RagConfigError(
            "RAG_EMBEDDING_MODEL y RAG_GENERATION_MODEL son el mismo modelo: usa un modelo de embeddings "
            "dedicado para los vectores y otro de chat para redactar la respuesta")
    raw_score = os.getenv("RAG_MIN_SCORE", "").strip()
    return RagSettings(
        qdrant_url=os.getenv("QDRANT_URL", "").strip() or "http://localhost:6333",
        embeddings_provider=provider,
        embedding_model=embedding_model,
        generation_model=generation_model,
        llm_base_url=os.getenv("RAG_LLM_BASE_URL", "").strip(),
        llm_api_key=os.getenv("RAG_LLM_API_KEY", "").strip(),
        min_score=float(raw_score) if raw_score else DEFAULT_MIN_SCORE[provider],
    )


def get_qdrant_client():
    """Cliente de Qdrant apuntando a QDRANT_URL (http://localhost:6333 desde tu máquina)."""
    from qdrant_client import QdrantClient

    return QdrantClient(url=get_settings().qdrant_url, timeout=10)


# ---------------------------------------------------------------------------
# 1. Preparar los datos: documentos → chunks
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Chunk:
    source_document: str     # "sla-delivery", "returns-policy", ...
    document_title: str      # el título (#) del documento: "SLA de Entrega"
    section: str             # "SLA de Entrega > Envío estándar ...": de dónde sale el chunk
    language: str            # "es"
    chunk_index: int         # posición del chunk dentro de su documento (0, 1, 2, ...)
    text: str                # el cuerpo del chunk, tal cual se pondrá en el prompt

    @property
    def point_id(self) -> str:
        """ID determinista: el mismo documento + índice da siempre el mismo ID en Qdrant."""
        return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{COMPANY}/{self.source_document}/{self.chunk_index}"))

    @property
    def embedding_text(self) -> str:
        """Lo que se embebe: título del documento + cuerpo. El título da contexto a chunks como
        «Costos de devolución: ...», que solos no dicen de qué documento vienen."""
        return f"{self.document_title}\n{self.text}"

    def payload(self) -> dict:
        """Metadatos que se guardan junto al vector (CONTEXT-14 §3, más `text` y el título)."""
        return {
            "company": COMPANY,
            "source_document": self.source_document,
            "document_title": self.document_title,
            "section": self.section,
            "language": self.language,
            "chunk_index": self.chunk_index,
            "text": self.text,
        }


_LIST_ITEM = re.compile(r"^\s*(?:[-*]|\d+[.)])\s+")


def normalize_text(text: str) -> str:
    """Preprocesado común a chunks y preguntas: espacios repetidos fuera y sin espacios en los extremos.

    No se quitan acentos ni se pasa a minúsculas: los modelos de embeddings multilingües ya
    entienden «envío» y «Envío», y cambiar el texto empeoraría lo que lee el LLM.
    """
    return re.sub(r"[ \t]+", " ", text).strip()


def _join_wrapped_lines(block: str) -> str:
    """Une las líneas cortadas a 80 columnas del Markdown, pero respeta cada elemento de lista.

    «- UPS: cobertura nacional completa, mejor tarifa para paquetes pesados\\n  (mayores a 5 kg).»
    pasa a una sola línea; dos elementos de lista siguen en líneas distintas.
    """
    lines: list[str] = []
    for raw in block.splitlines():
        line = raw.strip()
        if not line:
            continue
        if lines and not _LIST_ITEM.match(line):
            lines[-1] = f"{lines[-1]} {line}"
        else:
            lines.append(line)
    return normalize_text("\n".join(lines))


def _semantic_blocks(body: str) -> list[str]:
    """Parte el cuerpo del documento en unidades que no cortan una regla por la mitad.

    1. Separa por líneas en blanco: cada bloque es un párrafo o una lista.
    2. Une al bloque anterior un bloque que es una lista, o el que sigue a un párrafo que acaba en
       «:» (ese párrafo anuncia la lista: «Los compromisos ... varían según el servicio:»). Separados,
       la lista perdería su sujeto y el párrafo quedaría sin contenido.
    """
    raw_blocks = [block for block in re.split(r"\n\s*\n", body) if block.strip()]
    blocks: list[str] = []
    for block in raw_blocks:
        text = _join_wrapped_lines(block)
        starts_with_list = bool(_LIST_ITEM.match(text))
        previous_announces = bool(blocks) and blocks[-1].rstrip().endswith(":")
        if blocks and (starts_with_list or previous_announces):
            blocks[-1] = f"{blocks[-1]}\n{text}"
        else:
            blocks.append(text)
    return blocks


def _section_label(block: str, max_chars: int = 70) -> str:
    """Nombre corto de la parte del documento de la que sale el chunk.

    Los documentos no tienen subtítulos, así que se deriva del propio bloque: lo que va antes de
    los dos puntos si es corto («Ventana de devolución estándar», «España (Zaragoza)») o, si no, la
    primera frase recortada.
    """
    first_line = block.splitlines()[0]
    head = first_line.split(":", 1)[0].strip()
    if ":" in first_line and len(head) <= max_chars:
        return head
    sentence = re.split(r"(?<=[.:])\s", first_line, maxsplit=1)[0].rstrip(".:")
    if len(sentence) <= max_chars:
        return sentence
    return sentence[:max_chars].rsplit(" ", 1)[0] + "…"


def split_document(path: Path) -> list[Chunk]:
    """Un documento Markdown → sus chunks. Falla si el documento no tiene título o da < 3 chunks."""
    source_document = SOURCE_DOCUMENTS.get(path.name)
    if source_document is None:
        raise ValueError(f"{path.name} no está en la lista de documentos fuente del CONTEXT-14")
    language = path.name.rsplit(".", 2)[-2] if path.name.count(".") >= 2 else "es"
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    title_match = re.match(r"\s*#\s+(.+)\n", text)
    if not title_match:
        raise ValueError(f"{path.name} no empieza por un título Markdown (# ...)")
    title = title_match.group(1).strip()
    blocks = _semantic_blocks(text[title_match.end():])
    if len(blocks) < MIN_CHUNKS_PER_DOCUMENT:
        raise ValueError(f"{path.name} produce {len(blocks)} chunks; el CONTEXT-14 pide al menos {MIN_CHUNKS_PER_DOCUMENT}")
    return [
        Chunk(source_document, title, f"{title} > {_section_label(block)}", language, index, block)
        for index, block in enumerate(blocks)
    ]


def load_chunks(knowledge_base_dir: Path = KNOWLEDGE_BASE_DIR) -> list[Chunk]:
    """Preparar los datos: lee los 4 documentos fuente y devuelve todos sus chunks, en orden."""
    missing = [name for name in SOURCE_DOCUMENTS if not (knowledge_base_dir / name).is_file()]
    if missing:
        raise FileNotFoundError(f"Faltan documentos fuente en {knowledge_base_dir}: {missing}")
    chunks: list[Chunk] = []
    for name in SOURCE_DOCUMENTS:
        chunks.extend(split_document(knowledge_base_dir / name))
    return chunks


# ---------------------------------------------------------------------------
# 2. embed(): texto → vector
# ---------------------------------------------------------------------------

@lru_cache(maxsize=4)
def _fastembed_model(model_name: str):
    """Carga el modelo local una sola vez por proceso (tarda ~1-2 s; la primera vez lo descarga)."""
    from fastembed import TextEmbedding

    cache_dir = os.getenv("EMBEDDINGS_CACHE_DIR") or str(Path.home() / ".cache" / "fastembed")
    return TextEmbedding(model_name=model_name, cache_dir=cache_dir)


def get_openai_client():
    """Cliente de la API compatible con OpenAI (la de 4Geeks): misma URL y clave para los dos modelos."""
    from openai import OpenAI

    settings = get_settings()
    if not settings.llm_api_key:
        raise RagConfigError("Falta RAG_LLM_API_KEY en .env (la clave de la API de modelos de 4Geeks)")
    return OpenAI(api_key=settings.llm_api_key, base_url=settings.llm_base_url or None, timeout=30)


def embed(text: str) -> list[float]:
    """Convierte UN texto en un vector con el modelo de embeddings configurado.

    La misma función embebe los chunks al indexar y la pregunta al consultar: si se usaran
    modelos o preprocesados distintos, los vectores no serían comparables y la búsqueda fallaría.
    """
    text = normalize_text(text)
    if not text:
        raise ValueError("embed() necesita un texto no vacío")
    settings = get_settings()
    if settings.embeddings_provider == "fastembed":
        vector = next(iter(_fastembed_model(settings.embedding_model).embed([text])))
        return [float(value) for value in vector]
    if not settings.embedding_model:
        raise RagConfigError("Falta RAG_EMBEDDING_MODEL en .env (el ID del modelo de embeddings de 4Geeks)")
    response = get_openai_client().embeddings.create(model=settings.embedding_model, input=text)
    return list(response.data[0].embedding)


# ---------------------------------------------------------------------------
# 3. Guardar los vectores en Qdrant
# ---------------------------------------------------------------------------

def index_chunks(chunks: list[Chunk], *, client=None, embed_fn: EmbedFn | None = None,
                 collection_name: str = COLLECTION_NAME) -> int:
    """Recrea la colección y guarda un punto por chunk (vector + payload). Devuelve cuántos guardó.

    Estrategia «limpiar y recargar»: borrar y crear de nuevo la colección hace que repetir setup()
    no duplique puntos y que desaparezcan los chunks de un texto que ya no existe. Además fija el
    tamaño del vector al del modelo actual (si cambias de modelo, cambia la dimensión).
    """
    from qdrant_client import models

    if not chunks:
        raise ValueError("No hay chunks que indexar")
    client = client or get_qdrant_client()
    embed_fn = embed_fn or embed
    vectors = [embed_fn(chunk.embedding_text) for chunk in chunks]
    dimension = len(vectors[0])

    if client.collection_exists(collection_name):
        client.delete_collection(collection_name)
    client.create_collection(
        collection_name=collection_name,
        # Coseno: compara la dirección de los vectores, no su longitud. Es la métrica para la que
        # se entrenan los modelos de embeddings de texto.
        vectors_config=models.VectorParams(size=dimension, distance=models.Distance.COSINE),
    )
    client.upsert(
        collection_name=collection_name,
        points=[
            models.PointStruct(id=chunk.point_id, vector=vector, payload=chunk.payload())
            for chunk, vector in zip(chunks, vectors)
        ],
        wait=True,
    )
    logger.info("rag_indexed collection=%s points=%d dimension=%d", collection_name, len(chunks), dimension)
    return len(chunks)


def setup(knowledge_base_dir: Path = KNOWLEDGE_BASE_DIR, *, client=None, embed_fn: EmbedFn | None = None) -> int:
    """Punto de entrada de la indexación: documentos → chunks → vectores en Qdrant.

    Idempotente: se puede ejecutar las veces que haga falta (ver index_chunks).
    """
    chunks = load_chunks(knowledge_base_dir)
    return index_chunks(chunks, client=client, embed_fn=embed_fn)


def _utf8_console() -> None:
    """La consola de Windows usa cp1252 por defecto y mostraría «Pol�tica»: se fuerza UTF-8."""
    import sys

    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


def main() -> None:
    from dotenv import load_dotenv

    load_dotenv(REPO_ROOT / ".env", override=False)
    _utf8_console()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    parser = argparse.ArgumentParser(description="Indexa la base de conocimiento de TrackFlow en Qdrant")
    parser.add_argument("--dry-run", action="store_true", help="solo muestra los chunks, sin embeber ni guardar")
    args = parser.parse_args()

    chunks = load_chunks()
    for chunk in chunks:
        print(f"[{chunk.source_document} #{chunk.chunk_index}] {chunk.section}  ({len(chunk.text)} caracteres)")
    if args.dry_run:
        print(f"\n{len(chunks)} chunks (dry run: no se ha embebido ni guardado nada)")
        return
    settings = get_settings()
    total = setup()
    print(f"\n{total} chunks indexados en la colección '{COLLECTION_NAME}' de {settings.qdrant_url} "
          f"(embeddings: {settings.embeddings_provider} / {settings.embedding_model})")


if __name__ == "__main__":
    main()
