"""Endpoint de consulta RAG de Brasaland."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from data.pipelines.rag import query

router = APIRouter(
    prefix="/knowledge",
    tags=["Knowledge"],
)


class KnowledgeRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


class KnowledgeResponse(BaseModel):
    answer: str


@router.post("/query", response_model=KnowledgeResponse)
def knowledge_query(body: KnowledgeRequest):
    question = body.question.strip()

    if not question:
        raise HTTPException(
            status_code=422,
            detail="La pregunta no puede estar vacia",
        )

    try:
        answer = query(question)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Servicio de conocimiento no disponible",
        ) from exc

    return KnowledgeResponse(answer=answer)
