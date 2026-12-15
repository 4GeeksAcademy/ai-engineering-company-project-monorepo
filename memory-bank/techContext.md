# Tech Context — Nexova Solutions

## Stack tecnológico actual (heredado)

El panorama tecnológico de Nexova es un mosaico de herramientas que se introdujeron cada una para resolver un problema concreto y que nunca se han conectado de forma adecuada:

| Herramienta                                     | Propósito                                | Estado                                                                   |
| ----------------------------------------------- | ---------------------------------------- | ------------------------------------------------------------------------ |
| **HubSpot**                                     | CRM de ventas                            | Infrautilizado (~40% de adopción); sin automatización de secuencias      |
| **Zendesk (legacy)**                            | Helpdesk / Atención al cliente           | Sin integración; sin base de conocimiento centralizada                   |
| **Google Workspace**                            | Tejido conectivo entre herramientas      | Usado como sustituto de sistemas de gestión (Forms, Sheets, Docs, Drive) |
| **ATS propio (construido internamente, ~2010)** | Seguimiento de candidatos                | Obsoleto; sin capacidad de matching inteligente ni estado en tiempo real |
| **Hojas de cálculo (Google Sheets / Excel)**    | Gestión de formación, RRHH, informes     | Actuando como sistemas de gestión no diseñados para ello                 |
| **Google Forms**                                | Inscripciones, evaluaciones de desempeño | Sin integración ni análisis automático                                   |

## Deficiencias del stack actual

- **No hay telemetría** — no se sabe qué está ocurriendo en el negocio en ningún momento dado.
- **No hay registros centralizados** — cuando algo falla, el equipo de tecnología se entera a través de los usuarios.
- **No hay integración entre sistemas** — cada herramienta funciona de forma aislada.
- **No hay visibilidad en tiempo real** — los datos siempre llegan con retraso.
- **Despliegues manuales** — sin pipeline de CI/CD establecido.

## Decisiones arquitectónicas generales

Las soluciones que construya el equipo de AI Engineering para Nexova deben regirse por los siguientes principios:

### 1. Automatización inteligente como núcleo

La IA no apoya el producto; _es_ la ventaja competitiva. El scoring de CVs, el matching de candidatos, el RAG sobre bases de conocimiento y los agentes de soporte de primera línea son entregables centrales, no mejoras opcionales.

### 2. Pipeline de datos unificado

Se requiere un pipeline de datos único que alimente todos los dashboards de la empresa (marketing, ventas, selección, formación, soporte, RRHH y dirección ejecutiva), eliminando las fuentes de verdad múltiples y los informes manuales.

### 3. Visibilidad en tiempo real

Todos los dashboards y sistemas deben proporcionar información actualizada en tiempo real o con la mínima latencia posible, reemplazando los informes semanales en PDF preparados manualmente.

### 4. Monitorización y alertas

Telemetría y logging centralizados con alertas automáticas para detectar incidencias antes de que los usuarios las reporten, y umbrales estratégicos que notifiquen a la dirección cuando sea necesario.

### 5. Orientación a servicios B2B

Los usuarios no son consumidores anónimos sino equipos profesionales con flujos de trabajo y expectativas concretas. Cada sistema debe diseñarse pensando en consultores, agentes, account managers, formadores y directivos.

### 6. Modularidad por departamento

Cada área tiene datos diferentes, usuarios diferentes y definiciones de éxito diferentes. Las soluciones deben poder construirse de forma independiente pero compartir una infraestructura común (pipeline de datos, logging, autenticación, etc.).

### 7. Frontend de la web pública: estático + Tailwind CSS 4

La web corporativa (`uis/website/`) no necesita framework ni bundler. Se resuelve con HTML, CSS y JavaScript nativos, y Tailwind CSS 4 compilado por CLI.

- **Tailwind 4 con configuración CSS-first** — los design tokens viven en un bloque `@theme` dentro de `input.css`; no existe `tailwind.config.js`. La paleta (`navy`, `brand`, `accent`) se define una sola vez como variables CSS y Tailwind genera las utilidades a partir de ahí.
- **`dist/output.css` se versiona** — es el CSS que sirve el sitio. No hay paso de build en producción, así que el artefacto compilado forma parte del repositorio. `node_modules/` no se versiona.
- **Dependencias locales, no globales** — Tailwind 4 resuelve `@import "tailwindcss"` de forma relativa al fichero CSS de entrada, así que el proyecto necesita su propio `package.json` y su propio `node_modules/` dentro de `uis/website/`. Instalarlo globalmente o vía `npx` con caché temporal rompe la compilación.
- **`styles.css` como escape hatch acotado** — solo contiene lo que Tailwind no puede expresar: estilos de impresión, ancho del contador de caracteres y pulido de inputs nativos de número y fecha. Todo lo demás es utilidad de Tailwind en el marcado.
- **Verificación automatizada en el propio proyecto** — `scripts/audit.js` (auditoría estática de contratos HTML/ARIA/JS, sin dependencias), `scripts/test-validation.js` (pruebas de comportamiento con jsdom sobre el HTML real) y `html-validate` para la validación de especificación. Se ejecutan con `npm run check`.
- **Degradación elegante sin JavaScript** — el formulario no lleva `novalidate` en el HTML; lo inyecta `validation.js` al arrancar. Si el JS no carga, el navegador valida de forma nativa.

## Restricciones conocidas

- **El ATS actual está construido internamente y data de principios de los 2010** — es probable que requiera reemplazo o integración mediante API si existe.
- **Zendesk es legacy** — puede que no tenga API moderna o que esta sea limitada; considerar migración o adaptador.
- **Google Workspace es el tejido conectivo** — cualquier solución debe poder integrarse con el ecosistema Google (Sheets, Docs, Drive, Forms, Gmail, Calendar).
- **HubSpot está infrautilizado** — antes de añadir nuevas herramientas de ventas, hay que resolver la adopción y consistencia del CRM existente.
- **No existe infraestructura de datos centralizada** — no hay data warehouse, no hay logging centralizado, no hay pipeline ETL. Esto es una restricción de partida que debe resolverse como prerequisite.

## Capacidades tecnológicas que necesita construir el equipo

### Búsqueda semántica / RAG

- Sobre la base de datos de candidatos: _"encuentra perfiles con experiencia en ventas B2B y nivel C1 de inglés"_.
- Sobre la base de conocimiento de soporte al cliente.
- Sobre documentación técnica para el agente de ingeniería interna.

### Agentes de IA

- **Agente de prospección comercial** — que sugiera el ángulo de propuesta más adecuado para cada prospecto.
- **Agente de comunicación con candidatos** — que envíe emails automáticos de seguimiento.
- **Agente de soporte de primera línea** — chatbot que resuelva ~40% de consultas sin intervención humana.
- **Agente interno de RRHH** — que responda preguntas del equipo sobre políticas y beneficios.
- **Agente de ingeniería interna** — que responda preguntas de arquitectura consultando documentación técnica.
- **Asistente de IA para dirección** — consultable en lenguaje natural.

### Scoring y ranking automático de CVs

Pipeline de scoring de CVs con rankings explicables para el área de selección.

### Sistema de recomendación

Motor de recomendación de programas formativos en función del perfil del cliente.

### Dashboards y métricas

- Dashboard de marketing (visitas, fuentes de tráfico, tasas de conversión).
- Dashboard de pipeline de ventas.
- Dashboard de KPIs de RRHH (rotación, absentismo, tiempo de cobertura de vacantes).
- Dashboard de soporte en tiempo real.
- Dashboard ejecutivo unificado con KPIs de todas las áreas.

### Automatización de procesos

- Secuencias de prospección (primer contacto → seguimiento → cierre o descarte).
- Pipeline de contenido asistido por IA.
- Flujo automatizado de onboarding con checklists progresivos.
- Alertas para conversaciones sin actividad en ventas.
- Análisis de sentimiento de tickets de soporte.

### Plataformas y portales

- Rediseño completo de la web corporativa con SEO/GEO y schema.org.
- Plataforma de catálogo de formación con búsqueda e inscripción online.
- Portal del alumno con seguimiento de progreso.
- Portal de candidatos con estado en tiempo real.
- Portal interno de RRHH.

## Áreas de IA aplicada (retos principales)

1. **Búsqueda semántica** sobre base de datos de candidatos.
2. **Automatización de soporte de primera línea** que debe respetar SLAs (24h).
3. **Pipeline de scoring de CVs** con rankings explicables.
4. **Motor de recomendación** para programas formativos.
