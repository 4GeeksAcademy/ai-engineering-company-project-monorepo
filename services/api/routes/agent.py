"""Thin FastAPI adapter for the compiled LangGraph agent."""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from uuid import UUID

from agent_graph import (
    AgentGraphError,
    get_agent_trace,
    get_checkpoint,
    run_agent_graph,
)
from auth.dependencies import get_current_user

router = APIRouter(prefix="/agent", tags=["agent"])


class AgentQuestion(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    conversation_id: UUID | None = None

    @field_validator("question")
    @classmethod
    def require_nonblank_question(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Question cannot be blank")
        return value


class AgentAnswer(BaseModel):
    run_id: str
    conversation_id: str | None = None
    answer: str
    trace: list[dict]
    memory_proposal: dict | None = None


@router.post("/query", response_model=AgentAnswer)
def query_agent(
    payload: AgentQuestion,
    current_user: dict = Depends(get_current_user),
) -> AgentAnswer:
    try:
        conversation_id = str(
            payload.conversation_id or current_user["user_uuid"])
        result = run_agent_graph(
            payload.question,
            owner_user_uuid=str(current_user["user_uuid"]),
            conversation_id=conversation_id,
        )
    except AgentGraphError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The agent could not complete the request.",
        )
    if result["error"]:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail=result["error"])
    return AgentAnswer(
        run_id=result["run_id"],
        conversation_id=result.get("conversation_id"),
        answer=result["answer"],
        trace=result["trace"],
        memory_proposal=result.get("memory_proposal"),
    )


@router.get("/traces/{run_id}")
def trace_agent(run_id: str, _current_user: dict = Depends(get_current_user)) -> dict:
    trace = get_agent_trace(run_id)
    if trace is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail="Agent trace not found")
    checkpoint = get_checkpoint(run_id)
    return {**trace, "checkpoint": checkpoint}
