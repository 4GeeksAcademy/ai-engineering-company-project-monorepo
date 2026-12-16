# Progress — Nexova Solutions

## Estado Actual

### ✅ Completado

- [x] **Configuración del monorepo** — Estructura base de carpetas y documentación del repositorio template.
- [x] **Contexto de empresa** — Archivo `CONTEXT.es.md` cargado con el briefing completo de Nexova Solutions (descripción del negocio, organigrama, problemas por departamento y necesidades).
- [x] **Memory Bank inicial**:
  - [x] `proyectbrief.md` — Descripción del negocio, problema que resuelve y objetivo del proyecto.
  - [x] `techContext.md` — Stack tecnológico, decisiones de arquitectura y restricciones técnicas.
  - [x] `progress.md` — Este archivo de seguimiento.

### 🔄 En Progreso

- _(Ninguno — fase inicial de planificación)_

### ❌ Pendiente / No Iniciado

Todo el desarrollo de los entregables está pendiente. A continuación se listan los pasos previstos.

---

## Pasos Previstos (Hitos del Curso)

### 1. 🌐 Web — Sitio Corporativo

**Departamento:** Marketing y Comunicación (Carmen Ruiz)

**Objetivo:** Rediseñar la web corporativa de Nexova con optimización SEO/GEO y marcado schema.org.

**Entregables:**

- [ ] Landing page corporativa con diseño moderno, accesible y responsivo
- [ ] Optimización SEO on-page y marcado schema.org
- [ ] Pipeline de contenido asistido por IA (generación de artículos/blog)
- [ ] Dashboard de métricas de marketing (visitas, fuentes de tráfico, conversión)

**Carpeta:** `uis/website/`

---

### 2. 💻 Programación — Backend y API

**Departamento:** Transversal (todos los departamentos)

**Objetivo:** Implementar la API centralizada FastAPI con los primeros endpoints.

**Entregables:**

- [ ] Setup del proyecto FastAPI en `services/`
- [ ] Routers por dominio (candidatos, formación, ventas, etc.)
- [ ] Modelos Pydantic compartidos
- [ ] Endpoints CRUD básicos para datos de ejemplo
- [ ] Integración con base de datos

**Carpeta:** `services/`

---

### 3. 🔍 Backend — Pipeline de Selección

**Departamento:** Operaciones de Selección (Javier Almeida)

**Objetivo:** Construir un pipeline de selección asistido por IA con scoring y ranking de CVs.

**Entregables:**

- [ ] Sistema de scoring y ranking automático de CVs
- [ ] Rankings explicables (no solo puntuaciones opacas)
- [ ] Portal de candidatos con estado en tiempo real
- [ ] Agente de comunicación para emails automáticos de seguimiento

**Carpetas:** `services/`, `uis/`, `agents/`

---

### 4. 📊 Telemetría — Dashboards y Monitorización

**Departamentos:** Dirección Ejecutiva (Laura Mendoza), Tecnología (Sergio Molina), y todos los departamentos

**Objetivo:** Implementar telemetría, logging centralizado y dashboards en tiempo real.

**Entregables:**

- [ ] Pipeline de datos que alimente todos los dashboards (`data/pipelines/`)
- [ ] Dashboard ejecutivo unificado con KPIs de todas las áreas
- [ ] Dashboard de métricas de marketing
- [ ] Dashboard de soporte en tiempo real
- [ ] Dashboard de KPIs de RRHH
- [ ] Dashboard del pipeline de ventas
- [ ] Informe semanal generado automáticamente
- [ ] Alertas por umbrales estratégicos
- [ ] Telemetría y logging centralizados (infraestructura)

**Carpetas:** `services/`, `uis/`, `data/`, `infra/`

---

### 5. 📚 RAG — Búsqueda Semántica y Base de Conocimiento

**Departamentos:** Operaciones de Selección (Javier Almeida), Atención al Cliente (Roberto Díaz)

**Objetivo:** Implementar sistemas RAG para búsqueda semántica sobre candidatos y base de conocimiento de soporte.

**Entregables:**

- [ ] Sistema RAG sobre base de datos de candidatos ("encuentra perfiles con experiencia en ventas B2B y nivel C1 de inglés")
- [ ] Base de conocimiento centralizada con búsqueda semántica para soporte
- [ ] Chatbot de soporte de primera línea que resuelva el 40% de consultas sin intervención humana (vía RAG)
- [ ] Análisis de sentimiento de tickets para identificar clientes insatisfechos antes de que escalen

**Carpetas:** `agents/`, `services/`, `data/`

---

### 6. 🤖 Agentes — Asistentes de IA

**Departamentos:** Todos

**Objetivo:** Desarrollar agentes de IA autónomos o semi-autónomos para cada departamento.

**Entregables:**

- [ ] Agente de comunicación (emails automáticos de seguimiento a candidatos)
- [ ] Agente de ventas (sugiere el ángulo de propuesta más adecuado para cada prospecto)
- [ ] Agente interno de RRHH (responde preguntas sobre políticas y beneficios)
- [ ] Agente de ingeniería interna (responde preguntas de arquitectura consultando documentación técnica)
- [ ] Asistente ejecutivo para Laura Mendoza (consulta en lenguaje natural)
- [ ] Chatbot de asesoramiento formativo (construye planes personalizados)

**Carpetas:** `agents/`, `skills/`, `mcps/`

---

### 7. ⚙️ Workflows — Automatización y Orquestación

**Departamentos:** Ventas (Marcos Ibáñez), RRHH (Patricia Solís), y todos

**Objetivo:** Automatizar procesos manuales mediante flujos de trabajo orquestados.

**Entregables:**

- [ ] Automatización de secuencias de prospección (primer contacto → seguimiento → cierre o descarte)
- [ ] Alertas para conversaciones de ventas sin actividad
- [ ] Flujo automatizado de onboarding con checklists progresivos
- [ ] Workflows de sincronización entre sistemas (CRM, ATS, etc.)

**Carpetas:** `workflows/`

---

### 8. ⚡ Tiempo Real — Actualizaciones en Vivo

**Departamentos:** Atención al Cliente (Roberto Díaz), Operaciones de Selección (Javier Almeida)

**Objetivo:** Implementar capacidades en tiempo real para visibilidad de operaciones.

**Entregables:**

- [ ] Visibilidad en tiempo real del estado de cada candidato (portal)
- [ ] Dashboard de soporte en tiempo real (carga de trabajo, estado del backlog)
- [ ] Alertas automáticas de monitorización
- [ ] Portal del alumno con seguimiento de progreso en tiempo real

**Carpetas:** `services/`, `uis/`, `infra/`

---

## Próximos Pasos Inmediatos

1. **Setup del proyecto FastAPI** en `services/` con estructura base de routers
2. **Definir tipos compartidos** en `packages/shared/` para los dominios de Nexova (candidatos, clientes, cursos, tickets, etc.)
3. **Generar datos sintéticos** de ejemplo en `data/raw/` para cada departamento
4. **Comenzar con el hito Web** — construir la landing page corporativa en `uis/website/`

---

## Notas

- Este documento se actualizará a medida que se completen los hitos.
- Cada hito corresponde a un módulo del programa de AI Engineering de 4Geeks Academy.
- Los entregables pueden solaparse entre hitos (ej. un dashboard puede involucrar `services/`, `uis/` y `data/`).
- La IA es el núcleo del negocio: scoring de CVs, RAG, agentes y recomendaciones son entregables centrales, no opcionales.
