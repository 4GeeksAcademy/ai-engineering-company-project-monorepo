# Progress — Nexova Solutions

## Estado actual del desarrollo

> **Fecha:** 2026-12-15
> **Fase:** Planificación inicial / Discovery + primer entregable de Marketing

El proyecto se encuentra en una fase temprana de planificación. Se ha definido el briefing de empresa con el análisis de los problemas de cada departamento y se ha entregado la primera pieza funcional: el rediseño de la web corporativa pública (`uis/website/`). El resto de sistemas, automatizaciones y herramientas siguen sin comenzar.

## Lo que está hecho

- [x] **Briefing de empresa completo** — Documento interno (BRIEFING.es.md) con el análisis detallado de las 8 áreas de Nexova, sus problemas, necesidades y el contexto estratégico del proyecto.
- [x] **Memory Bank inicial creado** — Se han establecido los documentos fundacionales del proyecto:
  - `projectbrief.md` — Misión, visión, modelo de negocio, organización y problemas.
  - `techContext.md` — Stack tecnológico, decisiones arquitectónicas y restricciones.
  - `progress.md` — Este documento de seguimiento.
- [x] **Web pública rediseñada (`uis/website/`)** — Sitio estático de dos páginas con HTML5 semántico y Tailwind CSS 4:
  - `index.html` — landing con las tres líneas de servicio, método de trabajo, sectores y datos de contacto. Marcado Schema.org (`EmploymentAgency` + `WebSite`) en JSON-LD.
  - `application.html` — formulario de solicitud de talento: 3 fieldsets, 18 campos, etiquetas explícitas, `aria-describedby` por campo, `role="alert"` para errores y `role="status"` para el resultado.
  - `validation.js` — validación en tiempo real al salir del campo, bloqueo del envío, gestión de foco al primer campo inválido, contador de caracteres y simulación de envío correcto. Degradación elegante: `novalidate` se inyecta por JS, así que sin JavaScript el navegador valida de forma nativa.
  - Verificación automatizada: `npm run audit` (110 comprobaciones estáticas de contratos HTML/ARIA/JS), `npm run lint:html` (html-validate), `npm test` (31 pruebas de comportamiento con jsdom) y `npm run check` como pipeline agregado. Todo en verde.

## Lo que está en progreso

- [ ] **Definición de roadmap estratégico** — Priorizar los entregables por departamento en función del impacto y la dependencia técnica.

## Próximos pasos (siguientes acciones)

### Priorización y planificación

- [ ] Determinar el orden de ejecución de los proyectos por departamento. Candidatos lógicos:
  1. **Pipeline de datos centralizado** (prerrequisito para todos los dashboards).
  2. **Operaciones de Selección** (negocio principal, 40 consultores, mayor impacto en ingresos).
  3. **Infraestructura** (telemetría, logging, monitorización).
  4. **Soporte al Cliente** (incumplimiento recurrente de SLA).
  5. **Ventas** (pérdida de deals por falta de automatización).
  6. **Formación Corporativa** (catálogo invisible).
  7. **RRHH** (procesos manuales, sin métricas).
  8. **Marketing** (web desactualizada, sin medición).
  9. **Dirección Ejecutiva** (dashboard unificado + informes automáticos).
- [ ] Definir la arquitectura del pipeline de datos centralizado.
- [ ] Evaluar el estado del ATS propio (¿tiene API? ¿es viable integrarlo o hay que reemplazarlo?).
- [ ] Evaluar las capacidades de integración de Zendesk legacy.
- [ ] Auditar la adopción de HubSpot y definir plan de consistencia.

### Proyectos por departamento

#### 🌐 Marketing y Comunicación

- [ ] Rediseño completo de la web corporativa con SEO/GEO y schema.org.
- [ ] Pipeline de contenido asistido por IA.
- [ ] Dashboard de métricas de marketing (visitas, fuentes de tráfico, conversión).

#### 💼 Ventas y Desarrollo de Negocio

- [ ] Dashboard del pipeline de ventas.
- [ ] Automatización de secuencias de prospección (primer contacto → seguimiento → cierre o descarte).
- [ ] Alertas para conversaciones sin actividad.
- [ ] Agente de IA que sugiera el ángulo de propuesta más adecuado para cada prospecto.

#### 🧑‍🤝‍🧑 Recursos Humanos (interno)

- [ ] Portal interno de RRHH.
- [ ] Flujo automatizado de onboarding con checklists progresivos.
- [ ] Dashboard de KPIs de RRHH (rotación, absentismo, tiempo de cobertura de vacantes).
- [ ] Agente interno que responda preguntas sobre políticas y beneficios.

#### 🔍 Operaciones de Selección (negocio principal)

- [ ] Pipeline de selección asistido por IA con scoring y ranking automático de CVs.
- [ ] Sistema RAG sobre la base de datos de candidatos.
- [ ] Portal de candidatos con estado en tiempo real.
- [ ] Agente de comunicación que envíe emails automáticos de seguimiento.

#### 🎓 Formación Corporativa

- [ ] Plataforma de catálogo de formación con búsqueda e inscripción online.
- [ ] Sistema de recomendación que sugiera programas según el perfil del cliente.
- [ ] Portal del alumno con seguimiento de progreso.
- [ ] Chatbot de asesoramiento formativo que construya planes personalizados.

#### 📞 Atención al Cliente (servicio externalizado)

- [ ] Chatbot de soporte de primera línea que resuelva el 40% de las consultas sin intervención humana (RAG).
- [ ] Base de conocimiento centralizada con búsqueda semántica.
- [ ] Dashboard de soporte en tiempo real.
- [ ] Análisis de sentimiento de tickets para identificar clientes insatisfechos antes de que escalen.

#### 💻 Tecnología e Infraestructura

- [ ] Telemetría y logging centralizados.
- [ ] Pipeline de datos que alimente todos los dashboards de la empresa.
- [ ] Monitorización en tiempo real con alertas automáticas.
- [ ] Agente de ingeniería interna que responda preguntas de arquitectura consultando documentación técnica.

#### 📊 Dirección Ejecutiva

- [ ] Dashboard ejecutivo unificado con KPIs de todas las áreas en tiempo real.
- [ ] Informe semanal generado automáticamente.
- [ ] Alertas por umbrales estratégicos.
- [ ] Asistente de IA consultable en lenguaje natural.

### Decisiones pendientes

- [ ] ¿Reemplazar el ATS propio o construir una capa de integración sobre él?
- [ ] ¿Migrar de Zendesk legacy a una plataforma moderna de soporte?
- [ ] ¿Qué stack tecnológico concreto usar para los agentes de IA (LLMs, frameworks, vectordb)?
- [ ] ¿Estrategia de despliegue: cloud, on-premise o híbrido?
- [ ] ¿Qué herramienta de BI/dashboarding usar (Looker, Metabase, Grafana, Power BI, etc.)?
- [ ] ¿Base de datos vectorial para RAG (Pinecone, Weaviate, Qdrant, pgvector)?

## Riesgos y bloqueos identificados

- **Stack legacy sin documentación**: el ATS propio y Zendesk legacy pueden carecer de APIs modernas, lo que forzaría reescrituras o migraciones completas.
- **Adopción de herramientas**: HubSpot ya está infrautilizado; cualquier nueva herramienta corre el riesgo de correr la misma suerte si no se aborda el cambio cultural y de procesos.
- **Dependencia del pipeline de datos**: todos los dashboards y la visión unificada dependen de que exista un pipeline de datos centralizado, que es un proyecto de infraestructura con esfuerzo inicial significativo.
- **Capacidad del equipo de tecnología**: el equipo de Sergio Molina tiene solo 6 personas y ya mantiene el stack actual; habrá que considerar cómo escalar su capacidad o reducir su carga de mantenimiento.
