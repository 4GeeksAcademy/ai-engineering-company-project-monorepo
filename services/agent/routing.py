"""Clasificacion de consultas del agente."""

import re
import unicodedata

from services.agent.ticket_nodes import extract_ticket_id
from services.agent.inventory_nodes import extract_product


def normalize(text):
    return "".join(
        c for c in unicodedata.normalize("NFD", text.lower())
        if not unicodedata.combining(c)
    )


def detect_sources(question):
    text = normalize(question)

    sources = []

    if extract_ticket_id(question) is not None:
        sources.append("tickets")

    if extract_product(question) is not None:
        sources.append("inventory")

    needs_rag = re.search(
        r"\b(protocolo|procedimiento|politica|"
        r"beneficios|normativa|fidelidad)\b",
        text,
    )

    if needs_rag or not sources:
        sources.append("rag")

    return sources


def rag_question(question: str) -> str:
    """Extrae la parte documental de una consulta combinada."""

    parts = re.split(
        r"\s+y\s+|\s*;\s*",
        question,
        flags=re.IGNORECASE,
    )

    if len(parts) == 1:
        return question

    selected = [
        part.strip()
        for part in parts
        if extract_ticket_id(part) is None
        and extract_product(part) is None
        and part.strip()
    ]

    return " y ".join(selected) or question
