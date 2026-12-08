"""Endpoint del agente de soporte de Brasaland."""

import logging

from fastapi import APIRouter, HTTPException, Header
from pydantic import BaseModel

from services.agent.auth_context import backend_token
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
def agent_query(
    request: AgentRequest,
    authorization: str | None = Header(default=None),
):
    token = None

    if authorization:
        scheme, _, value = authorization.partition(" ")
        if scheme.lower() == "bearer" and value:
            token = value

    marker = backend_token.set(token)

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

    finally:
        backend_token.reset(marker)
