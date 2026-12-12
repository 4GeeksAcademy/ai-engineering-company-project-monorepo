"""POST /knowledge/query: el asistente RAG de TrackFlow para account managers (hito 24, CONTEXT-14).

    POST /knowledge/query   {"question": "¿Cuál es la ventana de devolución estándar?"}
    200                     {"answer": "La ventana estándar es de 30 días desde la entrega, ..."}

- El router no busca ni genera nada: llama a `query()` de data/pipelines/rag.py, que es
  retrieve() + generate_answer(). Toda la lógica del RAG vive allí, una sola vez.
- La respuesta solo lleva `answer`, el texto redactado por el modelo. Nunca chunks, payloads ni
  puntuaciones de Qdrant: esos van al log del servidor (logger `rag.pipeline`) para depurar.
- Requiere sesión (JWT), como el resto del backoffice: es una herramienta interna del equipo
  comercial, y cada pregunta cuesta una llamada al LLM.
- Errores, para que la UI nunca confunda un fallo con una respuesta vacía:
  422 pregunta vacía o de más de 1 000 caracteres · 503 falta configuración (modelo, clave) o
  Qdrant no responde · 502 el LLM de generación falló.
- Es un `def` (no `async def`): embed(), Qdrant y el LLM son llamadas bloqueantes, y FastAPI
  ejecuta los `def` en su pool de hilos sin bloquear el resto de peticiones.
"""

import logging
import time

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from data.pipelines import rag
from data.process.rag import RagConfigError
from services.api.security import get_current_user

logger = logging.getLogger("api.knowledge")

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


class KnowledgeQuestion(BaseModel):
    question: str = Field(..., min_length=1, max_length=rag.MAX_QUESTION_CHARS,
                          description="Pregunta en lenguaje natural del account manager.")


class KnowledgeAnswer(BaseModel):
    answer: str = Field(..., description="Respuesta redactada por el modelo a partir de la base de conocimiento.")


@router.post("/query", response_model=KnowledgeAnswer)
def ask_knowledge_base(body: KnowledgeQuestion, user: dict = Depends(get_current_user)) -> KnowledgeAnswer:
    """Responde con la voz de un vendedor de TrackFlow usando solo la base de conocimiento."""
    started = time.perf_counter()
    try:
        answer = rag.query(body.question)
    except ValueError as error:          # pregunta vacía (solo espacios) o demasiado larga
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error))
    except RagConfigError as error:      # falta RAG_GENERATION_MODEL, la clave, ...
        logger.error("knowledge_query_misconfigured error=%s", error)
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE,
                            "El asistente no está configurado: revisa las variables RAG_* del servidor")
    except rag.RagGenerationError as error:
        logger.error("knowledge_query_generation_failed error=%s", error)
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "El modelo de generación no respondió; inténtalo de nuevo")
    except Exception as error:  # noqa: BLE001 - Qdrant caído, modelo de embeddings sin descargar...
        logger.exception("knowledge_query_failed error=%s", type(error).__name__)
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE,
                            "La base de conocimiento no está disponible en este momento")
    logger.info("knowledge_query user=%s chars=%d answer_chars=%d ms=%.0f",
                user.get("id"), len(body.question), len(answer), (time.perf_counter() - started) * 1000)
    return KnowledgeAnswer(answer=answer)
