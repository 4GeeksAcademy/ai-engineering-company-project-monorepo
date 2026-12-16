# Tech Context — Nexova Solutions

## Stack Tecnológico

### Entorno de Desarrollo

| Componente                | Tecnología / Versión                    |
| ------------------------- | --------------------------------------- |
| Sistema base              | Ubuntu 24.04 (Dev Container)            |
| Python                    | 3.12                                    |
| Node.js                   | 22.x                                    |
| Gestor de paquetes JS     | pnpm (via Corepack)                     |
| Gestor de paquetes Python | pip + uv                                |
| Contenedores              | Docker (docker-outside-of-docker)       |
| Editor                    | VS Code con extensiones preconfiguradas |

### Stack de Aplicación

| Capa                  | Tecnología                                                                |
| --------------------- | ------------------------------------------------------------------------- |
| **Backend**           | FastAPI (Python 3.12) — API centralizada de la empresa                    |
| **Frontend**          | Por definir según el hito (TypeScript, posiblemente Next.js, React, etc.) |
| **Tipos compartidos** | TypeScript (`packages/shared/` → `@repo/shared-types`)                    |
| **Infraestructura**   | Docker, docker-compose (orquestación local)                               |
| **Automatización**    | n8n (workflows programados)                                               |
| **IA / Agentes**      | Frameworks y herramientas de AI Engineering (RAG, LangChain, etc.)        |
| **Servidores MCP**    | Model Context Protocol para acceso de agentes a datos y APIs              |

### Extensiones VS Code preconfiguradas

- 4Geeks Student
- Python (ms-python.python)
- Pylance (ms-python.vscode-pylance)
- Jupyter (ms-toolsai.jupyter)
- Docker (ms-azuretools.vscode-docker)
- Prettier (esbenp.prettier-vscode)
- ESLint (dbaeumer.vscode-eslint)
- Error Lens (usernamehw.errorlens)
- GitLens (eamodio.gitlens)

---

## Stack Actual de Nexova (Legado)

El panorama tecnológico actual de Nexova es un mosaico de herramientas desconectadas:

| Herramienta             | Propósito                                            | Estado                                           |
| ----------------------- | ---------------------------------------------------- | ------------------------------------------------ |
| **HubSpot**             | CRM                                                  | Solo el 40% del equipo lo actualiza regularmente |
| **Zendesk (legacy)**    | Helpdesk / Atención al cliente                       | Sin integrar, sin base de conocimiento           |
| **Google Workspace**    | Tejido conectivo (email, Drive, Forms, Sheets)       | Usado como sistema de gestión improvisado        |
| **ATS interno (2010s)** | Seguimiento de candidatos                            | Construido internamente, desactualizado          |
| **Hojas de cálculo**    | Múltiples procesos (vacaciones, formación, informes) | Actuando como sistemas de gestión                |

### Problemas del Stack Actual

- No hay telemetría ni logging centralizado.
- No hay una imagen clara del negocio en tiempo real.
- Los despliegues son manuales.
- Cuando algo falla, el equipo se entera a través de los usuarios.
- Los informes semanales se preparan manualmente (4-8 horas por manager).
- Los datos con los que se toman decisiones tienen siempre una semana de retraso.

---

## Decisiones de Arquitectura

### 1. Monorepo con carpetas por responsabilidad

El proyecto se organiza como un monorepo con una estructura clara de capas:

| Capa                  | Carpeta      | Responsabilidad                                          |
| --------------------- | ------------ | -------------------------------------------------------- |
| Contexto de empresa   | `CONTEXT.md` | Fuente única de verdad del dominio                       |
| Cara al usuario       | `uis/`       | Frontends (web, backoffice, dashboards)                  |
| Backend               | `services/`  | API FastAPI centralizada                                 |
| Datos                 | `data/`      | Datos crudos, pipelines, datasets procesados, evaluación |
| IA                    | `agents/`    | Agentes de IA autónomos o semi-autónomos                 |
| Capacidades IA        | `skills/`    | Instrucciones reutilizables para agentes                 |
| Conexión IA-sistemas  | `mcps/`      | Servidores Model Context Protocol                        |
| Automatización        | `workflows/` | Flujos n8n y orquestación                                |
| Código compartido     | `packages/`  | Librerías versionables (tipos, SDKs)                     |
| Recursos compartidos  | `shared/`    | Esquemas, plantillas, assets                             |
| Documentación         | `docs/`      | Arquitectura, ADRs, convenciones                         |
| Infraestructura       | `infra/`     | Docker, Terraform, despliegue                            |
| Scripts               | `scripts/`   | Automatización pequeña y repetible                       |
| Herramientas internas | `internal/`  | CLIs y utilidades con deps propias                       |

### 2. Backend centralizado (FastAPI)

- **Decisión:** Una sola API FastAPI para toda la empresa en lugar de múltiples microservicios.
- **Razón:** Reduce la complejidad inicial; se pueden extraer workers específicos solo cuando sea necesario.
- **Organización:** Routers/módulos por dominio (ej. candidatos, formación, ventas, telemetría).

### 3. IA en el núcleo del negocio

- La IA no es un complemento opcional, sino la ventaja competitiva central de Nexova.
- Los entregables de IA incluyen:
  - Scoring y ranking automático de CVs
  - Sistemas RAG (búsqueda semántica sobre candidatos, base de conocimiento de soporte)
  - Motores de recomendación formativa
  - Agentes de comunicación automatizada
  - Asistentes de IA consultables en lenguaje natural
  - Chatbot de soporte de primera línea
  - Análisis de sentimiento de tickets

### 4. Agentes conectados via MCP

- Los agentes de IA se conectan a sistemas externos (bases de datos, APIs, GitHub) mediante servidores Model Context Protocol (MCP).
- Esto permite acceso en vivo a datos y acciones sin acoplar el agente a implementaciones concretas.

### 5. Automatización con n8n

- Los flujos de automatización (notificaciones, sincronización de datos, ETL) se orquestan mediante n8n.
- Los workflows conectan servicios, pipelines de datos y agentes.

### 6. Datos: pipeline ETL estructurado

Flujo de datos definido: `raw/` → `pipelines/` → `process/` → consumido por `services/`, `uis/` o `agents/`.
La calidad se mide en `data/eval/` con golden sets y datasets de evaluación.

### 7. Tipos compartidos entre frontend y backend

- `packages/shared/` contiene tipos TypeScript (`@repo/shared-types`) usados tanto por `uis/` como por `services/`.
- Garantiza consistencia de contratos entre capas.

---

## Restricciones Técnicas

### Infraestructura y Entorno

1. **Entorno containerizado:** Todo el desarrollo ocurre dentro de un Dev Container (Ubuntu 24.04). No se asumen herramientas fuera del contenedor.
2. **Python 3.12:** Versión fija del intérprete Python. No usar features de versiones superiores.
3. **Node.js 22:** Versión fija del runtime JavaScript.
4. **pnpm como gestor JS:** Usar pnpm (via Corepack) para instalar dependencias JavaScript, no npm ni yarn.
5. **uv como gestor Python:** Usar uv para sincronizar dependencias Python cuando exista `pyproject.toml`.
6. **Docker disponible:** Se puede usar Docker para servicios auxiliares (bases de datos, etc.).

### Arquitectura

7. **Un solo backend FastAPI:** No crear múltiples microservicios sin una razón justificada. Añadir endpoints a la misma app y extraer workers solo cuando sea necesario.
8. **No mezclar responsabilidades en las carpetas:** Cada tipo de artefacto tiene su carpeta designada (ver tabla de arquitectura). Seguir la estructura del monorepo.
9. **Los agentes no llaman directamente a APIs externas:** Deben hacerlo a través de servidores MCP o tools definidas en `agents/`.
10. **Los pipelines de datos deben documentar origen y reglas de PII:** Todo dataset en `data/raw/` debe incluir documentación de su procedencia y tratamiento de datos personales.

### Desarrollo

11. **Formateo automático:** El proyecto formatea código automáticamente al guardar (Prettier + config de VS Code).
12. **ESLint + Pylance:** Se usan para linting de JavaScript/TypeScript y Python respectivamente.
13. **Jupyter disponible:** Se puede usar para experimentación y análisis exploratorio.
14. **Los agentes nuevos deben empezar desde la plantilla:** Usar `agents/_template/` como punto de partida.
15. **Las skills deben incluir SKILL.md:** Cada skill reutilizable debe tener su propio `SKILL.md` con instrucciones claras.

### Dominio de Negocio

16. **Datos de ejemplo sintéticos:** Se pueden generar datos sintéticos para desarrollo y pruebas, pero deben respetar la estructura del dominio real de Nexova.
17. **Cumplimiento de SLAs:** Los sistemas de soporte al cliente deben respetar el SLA comprometido de 24 horas.
18. **Rankings explicables:** Los sistemas de scoring de CVs deben proporcionar rankings explicables, no solo puntuaciones opacas.
19. **Multilingüismo:** La documentación del proyecto está disponible en español e inglés. Los sistemas orientados al usuario deben considerar ambos idiomas.
