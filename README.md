# TrackFlow Web Project

[![4Geeks Academy](https://img.shields.io/badge/4Geeks-Academy-blue)](https://4geeksacademy.com)
[![AI Engineering](https://img.shields.io/badge/track-AI%20Engineering-green)](https://4geeksacademy.com/es/programas-de-carrera/ingenieria-ia)

Entrega del proyecto web de TrackFlow, una empresa de transporte y logistica con seguimiento en tiempo real y atencion personalizada.

## Vision general

Este repositorio presenta una primera version funcional de la presencia digital de TrackFlow. El proyecto resuelve dos necesidades principales:

- presentar la marca con una landing clara, responsive y orientada a conversion,
- ofrecer un flujo inicial para enviar, rastrear y solicitar contacto desde una aplicacion web.

La solucion se ha desarrollado con una arquitectura frontend simple y mantenible, priorizando claridad, usabilidad y una organizacion de repo mas cercana a un proyecto real de entrega.

## Alcance de la entrega

La entrega actual incluye:

- Landing corporativa con propuesta de valor, beneficios, historia de marca y CTAs.
- Aplicacion operativa para particulares y empresas.
- Formularios con validacion en frontend.
- Flujo de rastreo con formato controlado.
- SEO basico tecnico con metadatos, Open Graph y JSON-LD.
- Documentacion funcional y tecnica separada del codigo fuente.

## Estructura final del proyecto

El repositorio ya no usa la raiz como contenedor de archivos sueltos. La entrega queda organizada por responsabilidad:

- [uis/website/trackflow-web](uis/website/trackflow-web): codigo fuente de la web publica.
- [uis/website/trackflow-web/index.html](uis/website/trackflow-web/index.html): landing principal.
- [uis/website/trackflow-web/application.html](uis/website/trackflow-web/application.html): aplicacion de envio, rastreo y contacto.
- [uis/website/trackflow-web/README.md](uis/website/trackflow-web/README.md): README especifico de la app web.
- [services/api](services/api): API FastAPI de analisis de incidencias (arranque y tests en [services/README.md](services/README.md#api--incident-analysis-api-fastapi)).
- [docs/trackflow-web](docs/trackflow-web): documentacion de la entrega.
- [docs/trackflow-web/README.md](docs/trackflow-web/README.md): resumen funcional y tecnico.
- [docs/trackflow-web/explicacion-index-html-trackflow.md](docs/trackflow-web/explicacion-index-html-trackflow.md): desglose detallado de la implementacion.

## Funcionalidades principales

### Landing

- Hero con carrusel de mensajes comerciales.
- Menu responsive y panel de login desplegable.
- Seccion de beneficios orientada a propuesta de valor.
- Registro de usuarios desde la propia portada.
- CTA hacia el flujo operativo.

### Aplicacion

- Flujo para particulares con envio y rastreo.
- Flujo para empresas con formulario de consulta.
- Seleccion de paises europeos.
- Gestion dinamica de multiples paquetes.
- Validacion de emails, numericos y tracking.

### Calidad de la experiencia

- Interfaz responsive.
- Uso de HTML semantico.
- Estados accesibles con atributos ARIA.
- JavaScript vanilla con logica separada por comportamiento.

## Stack tecnologico

- HTML5
- Tailwind CSS v3 compilado en build (`npm run build` en `uis/website` genera `trackflow-web/css/styles.css`)
- JavaScript vanilla
- JSON-LD para SEO semantico

## Como revisar la entrega

1. Abrir [uis/website/trackflow-web/index.html](uis/website/trackflow-web/index.html).
2. Recorrer la landing y validar navegacion, formularios y CTA.
3. Entrar en [uis/website/trackflow-web/application.html](uis/website/trackflow-web/application.html) para probar los flujos de envio, rastreo y contacto.
4. Consultar [docs/trackflow-web/README.md](docs/trackflow-web/README.md) para la explicacion global de la solucion.

## Entorno de desarrollo con Docker

Requisito: Docker Desktop (o Docker Engine + Compose v2).

```sh
cp .env.example .env      # solo la primera vez; rellena JWT_SECRET_KEY y DATABASE_URL
docker compose up --build
```

| Servicio | Contenedor | URL en el host | Recarga en caliente |
| --- | --- | --- | --- |
| Website (estatico) | `interfaces` | http://localhost:3000 | browser-sync |
| Backoffice con el Talent Pipeline (Next.js) | `interfaces` | http://localhost:3001 (Talent en `/talent`) | `next dev` |
| API FastAPI | `backend` | http://localhost:8000 (`/docs`) | `uvicorn --reload` |
| Broker de la cola de tareas (Redis) | `redis` | `localhost:6379` | - |
| Worker de Celery (tareas en segundo plano) | `worker` | - | reiniciar el contenedor |
| Flower (monitor de la cola) | `flower` | http://localhost:5555 | - |

- Las dos imagenes ([uis/Dockerfile](uis/Dockerfile), [services/Dockerfile](services/Dockerfile)) solo traen las dependencias; el codigo entra por bind mount, asi que cada cambio se ve sin reconstruir.
- Toda la configuracion sale del `.env` de la raiz (en `.gitignore`). [docker-compose.yml](docker-compose.yml) no contiene secretos.
- Red `trackflow-net`: entre contenedores se usa el nombre de servicio (`API_INTERNAL_URL=http://backend:8000`). El navegador corre en el host, fuera de esa red, por eso el backoffice llama a `http://localhost:8000`.
- Si cambias dependencias: `uv export --frozen --no-dev --no-hashes --no-emit-project --no-header -o services/requirements.txt` (Python) y despues `docker compose up --build -V` (`-V` renueva el volumen de `node_modules` del backoffice).

### Cola de tareas: worker de Celery y Flower (hito 22)

Las operaciones largas no se ejecutan en la API. `POST /reporting/pipeline-runs` (el pipeline
semanal, la operación más pesada) **encola** una tarea en Redis y responde al instante `202` con un
`task_id`. Un **worker de Celery**, en otro proceso y otro contenedor, la ejecuta. El estado se consulta
en `GET /tasks/{task_id}` (`pending`, `started`, `retry`, `success`, `failure` y el resultado).

```
Cliente → API (productor) → Redis (broker) → worker (consumidor) → Redis (resultado) → GET /tasks/{task_id}
```

**Levantar el worker**

```sh
docker compose up -d redis worker flower      # o todo con `docker compose up`
docker compose logs -f worker                 # una línea por intento: task_id, attempt, status, duration_ms
docker compose up -d --scale worker=2         # más workers sobre la misma cola
```

Sin Docker (desde la raíz del repo, con Redis en `localhost:6379` y `REDIS_URL` en `.env`):

```sh
uv run celery -A services.celery_app worker --loglevel=INFO               # Linux / macOS
uv run celery -A services.celery_app worker --loglevel=INFO --pool=solo   # Windows (prefork no existe en Windows)
uv run celery -A services.celery_app flower --port=5555                   # Flower
```

**Detener el worker**

```sh
docker compose stop worker      # parada en caliente: deja de aceptar tareas y termina la que está en curso
```

- Sin Docker, `Ctrl+C` hace lo mismo (parada en caliente). Un segundo `Ctrl+C` la corta en seco.
- Si una tarea no termina en `stop_grace_period` (2 min), Docker mata el proceso. El mensaje, sin
  ACK, no se pierde: Redis lo reentrega cuando pasa el `visibility_timeout`.
- Parar la API no detiene el worker, y los mensajes encolados se quedan en Redis hasta que haya
  un worker. Redis corre con `appendonly yes` (sobreviven a un reinicio) y `noeviction`.

**Reintentos y Dead Letter Queue.** Cada tarea se reintenta hasta 3 veces con backoff exponencial
(10, 20 y 40 s). Si el último intento también falla, queda en la tabla `task_dead_letters` con su
`task_id`, el intento, el error completo y la hora:

```sql
select task_id, task_name, attempt, error_type, failed_at from task_dead_letters order by failed_at desc;
```

Variables (todas con valor por defecto; ver [.env.example](.env.example)): `REDIS_URL`,
`TASKS_DATABASE_URL`, `CELERY_RETRY_BACKOFF_SECONDS`, `CELERY_TASK_SOFT_TIME_LIMIT_SECONDS`,
`CELERY_TASK_TIME_LIMIT_SECONDS`, `CELERY_WORKER_CONCURRENCY` y `FLOWER_PORT`. El detalle está en
[hito_22.md](hito_22.md).

## Modelo de predicción de ventas (hito 23)

¿Se pueden predecir los ingresos de los próximos meses a partir del histórico? Script:
[scripts/sales_forecast.py](scripts/sales_forecast.py). Datos: `data/raw/trackflow_sales.csv`
(120 meses `consolidated`, 2016-01 a 2025-12). Especificación: CONTEXT-13.

```sh
uv run python scripts/sales_forecast.py                       # entrena, evalúa y escribe data/eval/sales_forecast/
uv run pytest tests/pipelines/test_sales_forecast.py          # split 8/2 y ausencia de fuga de datos
```

Salidas en `data/eval/sales_forecast/`: `metrics.json`, `forecast_test.csv` (predicción y banda
mes a mes) y `forecast_test.png`.

### Cómo se evalúa sin hacer trampa

- **Split por fecha, sin barajar.** Entrenamiento: 2016-01 a 2023-12 (8 años, 96 meses).
  Prueba: 2024-01 a 2025-12 (2 años, 24 meses). Nada de la prueba se usa para entrenar, elegir
  hiperparámetros ni calcular la banda de variabilidad. Las pruebas unitarias lo comprueban:
  si se cambian por completo los valores reales de 2024-2025, la predicción no se mueve.
- **Predicción recursiva a 24 meses.** Desde diciembre de 2023 el modelo solo ve sus propias
  predicciones, igual que pasará cuando Finanzas pida "los próximos 2 años". En 2025 se apoya en
  lo que él mismo predijo para 2024, así que los errores se acumulan. Es más exigente que
  predecir solo el mes siguiente con datos reales.
- **Features causales.** Para el mes t solo se usan meses anteriores a t: crecimiento
  interanual de los 3 meses anteriores, sus medias y desviación rodantes (3 y 12 meses),
  crecimiento del último año cerrado (capta la alternancia 3%/9% del histórico), cuánto se
  desvió el mismo mes del año anterior de su media, y el calendario (mes, nov-dic, febrero).
  `shipments_processed` y `avg_revenue_per_shipment_eur` **no** son features: el ingreso es
  prácticamente su producto y no se conocen hasta que termina el mes (sería darle la
  respuesta al modelo).
- **Objetivo = crecimiento interanual, no euros.** RF y XGBoost no saben extrapolar: no predicen
  nada por encima del máximo que vieron al entrenar. Con un 6% de crecimiento anual,
  2024-2025 queda por encima de casi todo el histórico. El modelo predice cuánto crece cada mes
  respecto al mismo mes del año anterior y de ahí se reconstruyen los euros.
- **Referencia ingenua.** Se compara con "mismo mes del año anterior × crecimiento medio". Si el
  modelo no mejora esa regla, no aporta nada frente a una hoja de cálculo.

### Resultados en los 2 años de prueba (2024-2025)

Ingreso mensual medio en la prueba: **1 299 073 €**.

| Métrica | Random Forest | XGBoost | Referencia ingenua |
|---|---|---|---|
| MSE (EUR²) | 2,48·10⁹ | 3,31·10⁹ | 3,52·10⁹ |
| RMSE (€ y % del ingreso medio) | 49 760 € · 3,8% | 57 524 € · 4,4% | 59 336 € · 4,6% |
| **MAPE (error medio por mes)** | **3,1%** (≈40 400 €) | 4,0% (≈50 800 €) | 3,7% |
| R² | 0,915 | 0,887 | 0,880 |
| Gini normalizado | 0,913 | 0,909 | 0,903 |
| PSI predicción vs real | 0,25 | 1,32 | — |
| Meses reales dentro de la banda del 90% | **92%** (22/24) | 62% (15/24) | — |
| Error del total acumulado de 24 meses | −1,3% | −1,8% | — |
| MAPE dentro de muestra (train) | 1,8% | 1,3% | — |
| MAPE en validación cruzada temporal (solo train) | 3,3% | 4,6% | — |

![Predicción vs real 2024-2025](data/eval/sales_forecast/forecast_test.png)

**Para Finanzas, en una frase:** "Con el histórico hasta 2023 predijimos los 24 meses de 2024-2025
sin mirar los datos reales. En promedio cada mes nos desviamos un 3,1% (unos 40 000 €), el total
de los dos años quedó un 1,3% por debajo de lo real, y 22 de los 24 meses cayeron dentro del rango
que dimos." El MAPE es la métrica principal porque se explica sola: un porcentaje de error por
mes, en la misma unidad que el presupuesto. Va acompañado de la banda porque un único número
esconde la incertidumbre: la banda va de unos −6%/+7% en los meses de 2024 a −10%/+9% en los de
2025, porque cuanto más lejos se predice, más se acumulan los errores.

**Advertencia honesta:** la mejora sobre la referencia ingenua es real pero modesta (3,1% frente a
3,7% de MAPE). El negocio es muy regular, así que una regla simple ya acierta bastante. El valor
del modelo está en ese ~15% menos de error y sobre todo en una banda de variabilidad calibrada.

### Qué mide cada métrica

- **MSE (Mean Squared Error).** La media del error al cuadrado, en EUR². Penaliza mucho los
  errores grandes: un fallo de 100 000 € pesa 4 veces lo que uno de 50 000 €. Como EUR² no se lee
  directamente, se reporta también su raíz (RMSE, en €) como % del ingreso mensual medio.
- **R² (coeficiente de determinación; el "K2 Score" del ticket).** Qué fracción de la variación
  mes a mes del ingreso explica el modelo. 1 = toda; 0 = lo mismo que predecir siempre la media
  del periodo. 0,915 → explica el 91,5% de las subidas y bajadas de 2024-2025.
- **Gini normalizado.** Si el modelo ordena los meses de mayor a menor ingreso igual que la
  realidad (1 = orden perfecto, 0 = al azar). No mira los euros sino si distingue un febrero
  normal de un mes atípicamente bajo, que es lo que pide el CEO. 0,91 en los dos modelos: los dos
  capturan bien la estacionalidad.
- **PSI (Population Stability Index).** Cuánto cambia una distribución respecto a otra de
  referencia (< 0,10 estable, 0,10-0,25 cambio moderado, > 0,25 cambio significativo). Se usa dos
  veces:
  - *Predicción vs real en la prueba:* si las predicciones tienen la misma forma que los datos
    reales. RF está en el límite (0,25). El 1,32 de XGBoost refleja que sus predicciones se
    concentran en otros tramos que los reales (infraestima la primera mitad de cada año entre un
    4% y un 8%, y sobreestima agosto-octubre de 2024 y mayo-julio de 2025). Con 24 meses y 5 tramos el PSI es volátil, así que se lee como señal y no
    como veredicto.
  - *Train (2016-2023) vs prueba (2024-2025), por variable:*

    | Variable | PSI | Lectura |
    |---|---|---|
    | `revenue_eur` | 5,89 | Alto **por diseño**: con +6% anual, 2024-2025 cae entero en el tramo superior. Es la tendencia, no una anomalía. |
    | `shipments_processed` | 4,15 | Igual: crece el volumen. |
    | `avg_revenue_per_shipment_eur` | 0,48 | Cambio: el ingreso medio por envío sube de ~14,9 € a ~15,2 € (+2%). Vigilar, aunque con 24 meses es una señal débil. |
    | Índice estacional (ingreso / media del año) | 0,03 | Estable: la estacionalidad de 2024-2025 es la misma de siempre. |
    | Crecimiento interanual | 0,18 | Moderado: 2024 (+4%) y 2025 (+8%) siguen la alternancia, pero sin los extremos de 2017-2023. |

    El dataset solo trae la fila `consolidated`, así que **no se puede medir** el cambio de mezcla
    Los Ángeles / Zaragoza que menciona el CONTEXT-13. Para eso harían falta las filas `us` y `spain`.

### Por qué un MSE bajo no basta por sí solo

1. **Se puede conseguir memorizando.** Dentro del train el Random Forest tiene un MAPE del 1,8%;
   con datos que no vio, 3,1%. XGBoost: 1,3% en train, 4,0% en prueba. Si solo se reportara el
   error de entrenamiento, el peor de los dos modelos parecería el mejor. Por eso el error se mide
   únicamente con meses que el modelo no vio.
2. **No tiene escala propia.** 2,48·10⁹ EUR² no dice si es mucho o poco. Hay que compararlo con
   el ingreso (RMSE = 3,8% del ingreso medio) y con una referencia (la regla ingenua da 3,52·10⁹;
   el modelo es un 30% mejor en MSE, pero solo un 15% en MAPE).
3. **No dice nada de la incertidumbre.** Los dos modelos tienen un MSE parecido, pero la banda de
   XGBoost solo contiene el 62% de los meses reales cuando promete un 90%. Ofrecerle eso a
   Finanzas sería venderle una seguridad que el modelo no tiene.
4. **No dice nada del orden ni del sesgo.** Un MSE bajo puede convivir con un modelo que siempre
   predice de menos (los dos infraestiman un 1-2% el total) o que confunde un febrero normal con
   una caída. Para eso están el Gini y el error del total acumulado.
5. **No detecta que el mundo haya cambiado.** El MSE se calcula a posteriori. El PSI avisa de si
   los datos nuevos se parecen a los de entrenamiento (como el +2% del ingreso por envío).

### Random Forest o XGBoost: elegimos Random Forest

No es que uno sea "mejor" en general. Es que este caso tiene las características en las que RF
es más fuerte:

- **Pocos datos.** Hay 72 filas de entrenamiento (2018-2023; los dos primeros años se usan para
  construir los lags). RF promedia cientos de árboles independientes entrenados con muestras
  distintas: es robusto y apenas necesita ajuste. XGBoost construye árboles en serie corrigiendo
  el error del anterior. Con muchos datos eso suele ganar, pero con 72 filas tiende a ajustarse
  al ruido y depende mucho de los hiperparámetros, que no se pueden ajustar bien sin un conjunto
  de validación que aquí casi no existe.
- **La elección no depende del test.** En la validación cruzada temporal dentro del train (cada
  año 2020-2023 predicho con los años anteriores), RF ya tenía menos error: 3,3% frente a 4,6%.
  La prueba 2024-2025 lo confirma (3,1% frente a 4,0%) pero no es la razón de la elección.
- **Banda calibrada.** Con el mismo método de banda para los dos, la de RF cubre el 92% de los
  meses (promete un 90%) y la de XGBoost el 62%. Para un pronóstico financiero, que el rango sea
  fiable importa tanto como el punto central.
- **Limitación común.** Ninguno de los dos extrapola tendencias. Eso se resolvió prediciendo el
  crecimiento interanual en lugar de los euros, igual para los dos.

Con más historia (por ejemplo, datos semanales o por mercado) habría que repetir la comparación:
ahí XGBoost bien regularizado podría pasar delante.

### Cómo se calcula la banda de variabilidad

Igual para los dos modelos, solo con datos de entrenamiento:

1. Validación cruzada temporal sobre el train: los años 2020, 2021, 2022 y 2023 se predicen
   cada uno con un modelo entrenado solo con los años anteriores. Se guardan esos 48 errores
   (nunca los de dentro de muestra: el RF casi memoriza el train y la banda saldría irrealmente
   estrecha).
2. 500 escenarios Monte Carlo: a cada mes predicho se le suma un error tomado de esa lista, en
   bloques de 12 meses consecutivos. Así, si el modelo se equivoca con el crecimiento de un año,
   se equivoca en todos sus meses a la vez, como pasa en la realidad. Los errores se propagan solos
   por la recursión, por eso la banda se ensancha en 2025.
3. La banda es el percentil 5-95 de los 500 escenarios (intervalo del 90%).

### Evaluación técnica: ajuste, estabilidad y acción correctiva

```sh
uv run python scripts/evaluate_sales_forecast.py                  # CV temporal + curva de aprendizaje (solo train)
uv run pytest tests/pipelines/test_sales_forecast_evaluation.py   # orden cronológico de los folds, sin fuga
```

Validación cruzada temporal de 5 folds (2019-2023, un año natural por fold) solo sobre el train.
El Random Forest está **bien ajustado**: su error de entrenamiento queda en el ruido irreducible
(≈2,9%), y su RMSE de validación es 4,66 ± 1,79% en los 5 folds y 3,91 ± 0,65% con 5 o más años de
historia. La métrica principal es el **RMSE**, porque un error grande en temporada alta cuesta
más que proporcionalmente. **Acción correctiva propuesta:** anclar la predicción a la media del año
anterior × el índice estacional medio, en vez de al mismo mes del año anterior. En la CV baja el
RMSE a 3,24 ± 0,33%. Todavía no está aplicada al modelo. Reporte completo, curva y evidencia en
[data/eval/evaluation_report.md](data/eval/evaluation_report.md).

## Asistente comercial RAG (hito 24)

Asistente para los account managers (CONTEXT-14): responde en lenguaje natural, con la voz de un
vendedor de TrackFlow, usando solo la base de conocimiento de `docs/company-knowledge-base/` (SLA,
devoluciones, transportistas, almacenamiento). Diseño: [docs/rag/rag-design.md](docs/rag/rag-design.md).
Proceso paso a paso: [hito_24.md](hito_24.md).

```sh
docker compose up -d qdrant                          # base vectorial: http://localhost:6333/dashboard
uv run python -m data.process.rag                    # indexar los documentos (repetible, no duplica)
uv run python -m data.pipelines.rag --retrieve-only "¿Ventana de devolución?"   # qué recupera la búsqueda
uv run python -m data.pipelines.rag "¿Ventana de devolución?"                   # respuesta generada
uv run python scripts/evaluate_rag_retrieval.py      # Recall@3 (hoy 13/13 = 100%, min_score 0.41)
uv run python -m pytest tests/pipelines/test_rag.py tests/knowledge
```

- API: `POST /knowledge/query` `{"question": "..."}` → `{"answer": "..."}` (con sesión). En el
  backoffice: menú «Asistente comercial» (`/knowledge`).
- Configuración en `.env` (ver `.env.example`): `QDRANT_URL` y las variables `RAG_*`. El modelo de
  embeddings y el de generación son distintos; la generación necesita los datos de la API de modelos
  de 4Geeks (`RAG_GENERATION_MODEL`, `RAG_LLM_BASE_URL`, `RAG_LLM_API_KEY`). Sin ellos el endpoint
  responde 503. Al cambiar de modelo de embeddings, reindexa y recalibra `RAG_MIN_SCORE`.

## Estado actual

El proyecto esta preparado como entrega frontend seria y ordenada. La base resuelve presentacion, experiencia de usuario, validaciones y documentacion. La siguiente fase natural seria conectar esta interfaz con servicios reales de autenticacion, tracking y gestion operativa.

## Siguientes ampliaciones posibles

- Integracion con backend real.
- Persistencia de usuarios y solicitudes.
- Tracking conectado a datos reales.
- Analitica de conversion y eventos.
- Automatizacion de pruebas de interfaz.

## Autor y contexto

Proyecto desarrollado dentro del itinerario de AI Engineering de 4Geeks Academy, adaptado al caso de negocio TrackFlow como entrega estructurada de producto web y documentacion.
Is it a CLI tool with its own package?     → internal/
```

---

## Repository structure (tree)

```text
ai-engineering-company-project-monorepo/
├── README.md / README.es.md   # This guide
├── CONTEXT.md                 # ← Replace with your company briefing
├── docker-compose.yml         # ← Local dev orchestration (repo root)
├── uis/                       # Frontends (website, backoffice, dashboards)
├── services/                  # Centralized FastAPI company API
├── data/
│   ├── raw/                   # Source datasets
│   ├── pipelines/             # ETL/ELT jobs
│   ├── process/               # Clean / intermediate outputs
│   └── eval/                  # Evaluation sets and metrics
├── agents/                    # AI agents (+ _template/ starter)
├── skills/                    # Reusable agent skills
├── mcps/                      # MCP servers for tool access
├── workflows/                 # n8n and automation flows
├── packages/                  # Shared libraries (@repo/shared-types, …)
├── shared/                    # Schemas, templates, loose assets
├── docs/                      # Architecture and cross-cutting docs
├── infra/                     # Docker, Terraform, deployment
├── scripts/                   # Helper scripts
└── internal/                  # Internal CLIs and dev tools
```

---

## Links

- [4Geeks Academy — AI Engineering](https://4geeksacademy.com/es/programas-de-carrera/ingenieria-ia)
- [How to start a coding project](https://4geeks.com/lesson/how-to-start-a-project)

---

## Contributors

This template was built as part of the 4Geeks Academy AI Engineering Career Program by [@marcogonzalo](https://www.linkedin.com/in/marcogonzalo) and [@alezanchezr](https://x.com/alesanchezr) and many other contributors. Find out more about our [AI Engineering Course](https://4geeksacademy.com/en/career-programs/ai-engineering), and [other courses](https://4geeksacademy.com/en/program-comparison).

You can find other templates and resources like this at the [4Geeks Academy GitHub page](https://github.com/4geeksacademy).

_This template is maintained by 4Geeks Academy for the AI Engineering track. For exclusive use in the programme._
