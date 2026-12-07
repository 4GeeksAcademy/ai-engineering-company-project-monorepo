"""Authenticated endpoint for coordinator-facing policy answers."""

from data.pipelines.rag import query as query_rag
from auth.dependencies import get_current_user
import logging
import sys
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/knowledge", tags=["knowledge"])


class KnowledgeQuestion(BaseModel):
    question: str = Field(min_length=1, max_length=1000)

    @field_validator("question")
    @classmethod
    def require_nonblank_question(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Question cannot be blank")
        return value


class KnowledgeAnswer(BaseModel):
    answer: str


@router.post("/query", response_model=KnowledgeAnswer)
def ask_knowledge_base(
    payload: KnowledgeQuestion,
    _current_user: dict = Depends(get_current_user),
) -> KnowledgeAnswer:
    try:
        answer = query_rag(payload.question)
    except Exception as error:
        logger.warning("Knowledge query unavailable (%s)",
                       type(error).__name__)
        raise HTTPException(
            status_code=503,
            detail="The knowledge service is temporarily unavailable.",
        ) from error
    return KnowledgeAnswer(answer=answer)
