# Servidor MCP de Brasaland

## Objetivo

Integrar las operaciones de Brasaland con un servidor
Model Context Protocol (MCP), protegido mediante OAuth 2.0
y tokens JWT, para su utilizacion desde agentes de IA.

## Arquitectura

- Servidor MCP construido con FastMCP.
- Emisor OAuth mediante Keycloak.
- Backend FastAPI de Brasaland.
- Integracion con el agente LangGraph.
- Base de conocimiento RAG.
- Dos servicios MCP gestionados mediante Docker Compose.

## Seguridad

- Tokens con una duracion de 300 segundos.
- Permisos diferenciados por cliente.
- Principio de minimo privilegio.
- Inventario exclusivamente de lectura.
- Bloqueo de escalada de permisos.
- Rechazo de peticiones sin token.
- Credenciales mediante variables de entorno.

## Clientes OAuth

| Cliente | Permisos autorizados |
|---|---|
| brasaland-agent | incidents:read, inventory:read |
| brasaland-ticket-manager | incidents:read, incidents:write |
| brasaland-inventory-viewer | inventory:read |
| brasaland-nobody | Ninguno |

## Gestion de errores

- HTTP 401
- FORBIDDEN_SCOPE
- VALIDATION_ERROR
- TICKET_NOT_FOUND
- INVENTORY_READ_ONLY
- UPSTREAM_UNAVAILABLE

## Resultados de validacion

- Regresion: 30 pruebas superadas.
- Codigos de error: 5 pruebas superadas.
- Seguridad y escalada de permisos: 8 comprobaciones.
- Validacion final Docker: 5 comprobaciones.
- Emision de tokens: 4 clientes validados.
- Dos contenedores operativos mediante Docker Compose.
- Discovery y consultas mediante MCP Inspector.
- Ciclo de creacion, consulta y cierre de incidencias.

Los resultados corresponden a distintas ejecuciones.

## Entorno validado

- Backend: puerto 8000.
- Servidor MCP: puerto 8002.
- Emisor OAuth: puerto 8181.

## Evidencias

Los resultados de las pruebas se encuentran en docs/mcp/.

## Limitaciones

La validacion se ha realizado en Codespaces.
El acceso externo mediante URL publica no se ha verificado.
UPSTREAM_UNAVAILABLE se ha probado de forma aislada.
La reproduccion requiere configurar las credenciales
localmente y disponer del backend operativo.

## Instalacion y ejecucion

Requisitos: Python, uv, Docker, Docker Compose y backend
de Brasaland configurado.

Instalar dependencias:

```bash
uv sync --locked
```

Configurar localmente las siguientes variables:

- KC_BOOTSTRAP_ADMIN_USERNAME
- KC_BOOTSTRAP_ADMIN_PASSWORD
- MCP_AGENT_CLIENT_SECRET
- MCP_MANAGER_CLIENT_SECRET
- MCP_VIEWER_CLIENT_SECRET
- MCP_NOBODY_CLIENT_SECRET
- MCP_BACKEND_USERNAME
- MCP_BACKEND_PASSWORD

Los secretos deben ser privados y no incluirse en Git.

Configuracion del entorno validado:

```bash
export MCP_ISSUER_PORT=8181
export MCP_PORT=8002
export MCP_RESOURCE_URL=http://127.0.0.1:8002/mcp
export MCP_AUTH_ISSUER=http://127.0.0.1:8181/realms/brasaland
export MCP_URL=http://127.0.0.1:8002/mcp/
export AGENT_BACKEND_URL=http://127.0.0.1:8000
```

Con el backend operativo y las credenciales configuradas,
arrancar primero el emisor OAuth:

```bash
docker compose -p brasaland-mcp-check -f docker-compose.mcp.yml up -d mcp-issuer
```

Comprobar que el emisor responde con HTTP 200:

```bash
curl -f http://127.0.0.1:8181/realms/brasaland/.well-known/openid-configuration
```

Arrancar el servidor MCP:

```bash
docker compose -p brasaland-mcp-check -f docker-compose.mcp.yml up -d --build --no-deps mcp
```

Ejecutar las pruebas:

```bash
uv run pytest -o addopts="" tests/mcps/ tests/pipelines/test_external_tools_evals.py -q
```

## Librerias principales

- FastMCP
- MCPAuth 0.2.0b1
- langchain-mcp-adapters 0.3.1
- Starlette
- Pydantic
- HTTPX
- pytest

## Validacion externa

Se utilizo MCP Inspector mediante CLI para comprobar
el descubrimiento y la ejecucion de herramientas MCP.
MCP Playground no estaba disponible durante la validacion.

