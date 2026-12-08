"""Contexto de autenticacion por ejecucion."""

from contextvars import ContextVar

backend_token = ContextVar(
    "backend_token",
    default=None,
)
