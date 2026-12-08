# Agente de soporte con LangGraph - Parte 2

## Objetivo

Ampliar el agente de Brasaland para consultar
conocimiento documental y datos operativos en tiempo real.

## Implementacion

- Herramienta de consulta de incidentes mediante API real.
- Herramienta adicional de consulta de inventario.
- Contratos tipados de entrada y salida.
- Operaciones exclusivamente de lectura.
- Timeout de 5 segundos en ambas herramientas.
- Rutas de fallback ante errores y recursos inexistentes.
- Enrutamiento automatico mediante reglas deterministas.
- Consultas combinadas entre RAG y herramientas externas.
- Autenticacion JWT por peticion mediante ContextVar.
- Persistencia SQLite y tracing de ejecucion.
- Validacion numerica de respuestas documentales.

## Resultados verificados

- 26 pruebas automatizadas superadas.
- 11 nuevas pruebas respecto a la Parte 1.
- 18 fragmentos documentales indexados en Qdrant.
- Consulta real del ticket 1: estado resolved.
- Consulta autenticada de inventario: Chimichurri, 10 litros.
- Consulta combinada de tickets y programa de fidelidad.
- Fallback sin credenciales y ante tickets inexistentes.

## Evidencias

Disponibles en data/eval/external_tools_evidence/.

## Limitaciones

El enrutamiento utiliza reglas deterministas y no cubre
todas las formulaciones posibles del lenguaje natural.

Timeout HTTP de 5 segundos y fallback verificado mediante una prueba automatizada con timeout simulado.

La comprobacion de credenciales en evidencias no
constituye una auditoria integral de seguridad.

## Valor empresarial

El agente centraliza consultas de soporte, conocimiento
corporativo e inventario, reduciendo la necesidad de
consultar diferentes sistemas de forma manual.

## Validacion final

- 26 pruebas superadas en 2,12 segundos.
- Evaluaciones sobre trazas reales de tickets y RAG.
- Validacion de respuestas combinadas.
- Prueba automatizada de fallback por timeout.
- Regresion de las funcionalidades de la Parte 1.

## Arquitectura

Diagrama generado desde el grafo compilado:
docs/agent/external-tools-graph.mmd
