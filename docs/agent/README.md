# Agente de soporte Brasaland con LangGraph

## Objetivo

Migrar el sistema RAG existente a una arquitectura
de agente basada en LangGraph, con un flujo explicito,
trazable y evaluable.

## Implementacion

- Estado minimo mediante TypedDict.
- Nodos independientes.
- Aristas condicionales.
- Compilacion explicita del grafo.
- Reutilizacion del RAG existente.
- Checkpointing persistente mediante SQLite.
- Trazas persistentes en formato JSON.
- Endpoint POST /agent/query.
- Gestion de errores internos.

## Resultados verificados

- 18 chunks indexados en Qdrant.
- Tres rutas de ejecucion comprobadas.
- Cinco evaluaciones del agente superadas.
- Cinco tests RAG anteriores superados.
- Total: 15 pruebas superadas en 1,60 segundos.
- Anclaje al documento oficial de fidelizacion.
- Cuatro checkpoints recuperados entre procesos.

## Limitaciones

SQLite permite persistencia local. Para despliegues
distribuidos se recomienda almacenamiento compartido.

Las trazas de ejecucion deben protegerse en produccion.

## Evidencias

data/eval/agent_evidence/

## Ejecutar evaluaciones

uv run pytest tests/pipelines/test_agent_runtime.py tests/pipelines/test_agent_evals.py tests/pipelines/test_rag.py -v --no-cov


## Mejoras profesionales

- Persistencia de checkpoints mediante SQLite.
- Metricas de latencia por nodo y tiempo total.
- Cinco pruebas adicionales de ejecucion.
- Verificacion de persistencia entre procesos.
- Evaluaciones sobre trazas reales y pruebas con mocks.
