"""Endpoint del agente de soporte de Brasaland."""

import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from services.agent.tracing import run_agent

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/agent",
    tags=["Agent"],
)


class AgentRequest(BaseModel):
    question: str


class AgentResponse(BaseModel):
    run_id: str
    answer: str
    status: str


@router.post("/query", response_model=AgentResponse)
def agent_query(request: AgentRequest):
    try:
        result = run_agent(request.question)

        return AgentResponse(
            run_id=result["run_id"],
            answer=result["answer"],
            status=result["status"],
        )

    except Exception as exc:
        logger.error(
            "Agent execution failed: %s",
            type(exc).__name__,
        )

        raise HTTPException(
            status_code=500,
            detail="No se pudo completar la consulta del agente.",
        ) from exc
