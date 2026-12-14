# Diseño del asistente RAG de TrackFlow

Asistente para los account managers y el equipo de business development de Miguel Torres
(Director Comercial). Responde en lenguaje natural, con la voz de un vendedor de TrackFlow, a
preguntas sobre SLA, devoluciones, transportistas y tarifas de almacenamiento, usando solo los
acuerdos estándar. Especificación: [CONTEXT-14](../../CONTEXTs/CONTEXT-14-trackflow.es.md).
Proceso de implementación paso a paso: [hito_24.md](../../hito_24.md).

Este documento explica el stack sin tener que leer el código.

---

## 1. Piezas y dónde viven

| Responsabilidad | Función | Archivo |
|---|---|---|
| Corpus de conocimiento | — | `docs/company-knowledge-base/` (4 documentos `.es.md`) |
| Preparar los datos (leer y trocear) | `load_chunks()` | `data/process/rag.py` |
| Texto → vector | `embed()` | `data/process/rag.py` |
| Guardar los vectores | `index_chunks()` | `data/process/rag.py` |
| Indexación completa | `setup()` = `load_chunks()` + `index_chunks()` | `data/process/rag.py` |
| Buscar | `retrieve()` | `data/pipelines/rag.py` |
| Armar el prompt y generar | `build_messages()`, `generate_answer()` | `data/pipelines/rag.py` |
| Punto de entrada único | `query()` = `retrieve()` + `generate_answer()` | `data/pipelines/rag.py` |
| Endpoint HTTP | `POST /knowledge/query` | `services/routers/knowledge.py` |
| UI | `/knowledge` («Asistente comercial») | `uis/backoffice/app/(protected)/knowledge/` |
| Base vectorial | Qdrant v1.20.3, colección `trackflow_knowledge` | `docker-compose.yml` (servicio `qdrant`) |
| Tests | 40 + 10 (Python), 12 (Jest) | `tests/pipelines/test_rag.py`, `tests/knowledge/`, `uis/backoffice/__tests__/knowledge*.test.ts` |
| Eval de retrieval | Recall@3 | `scripts/evaluate_rag_retrieval.py`, `data/eval/test-queries.json` |

Cada pieza se puede cambiar sin tocar las demás: otro modelo de embeddings solo afecta a
`embed()`; otra base vectorial, a `index_chunks()` y `retrieve()`; otro LLM, a
`generate_answer()`. El endpoint y la UI solo conocen `query()`.

---

## 2. Proceso RAG de extremo a extremo

```
 INDEXACIÓN (offline: al cambiar los documentos)
 ─────────────────────────────────────────────────────────────────────────────────────────
 docs/company-knowledge-base/*.es.md
   │ 1. load_chunks(): lee los 4 archivos, separa el título (#) y parte el cuerpo en bloques
   │    semánticos → 14 chunks con source_document, section, language, chunk_index, text
   ▼
 2. embed("título\ntexto del chunk") → vector de 384 números (uno por chunk)
   ▼
 3. index_chunks(): borra y recrea la colección trackflow_knowledge (coseno, 384) y guarda
    14 puntos {id uuid5, vector, payload}
                                                  Qdrant  ◄──────────────┐
 CONSULTA (online: cada pregunta)                                         │
 ─────────────────────────────────────────────────────────────────────────┼───────────────
 UI /knowledge ──POST /knowledge/query {"question"}──► router (JWT, validación)
                                                       │ query(question)
                                                       ▼
 4. retrieve(): embed(pregunta) → Qdrant: 5 vecinos más cercanos ────────┘
               → descarta los de similitud < min_score (0,45) → 0-5 payloads con score
   ▼
 5. build_messages(): system = voz del vendedor + reglas de negocio;
                      user = CONTEXTO numerado con su fuente + PREGUNTA
   ▼
 6. generate_answer(): LLM de generación (chat completions, temperature 0,1) → texto
   ▼
 7. router → {"answer": "..."} → UI. Los chunks y sus scores solo van al log del servidor.
```

Puntos de diseño:

- **La respuesta siempre la redacta el modelo.** Incluso sin contexto: `generate_answer()` recibe el
  marcador «contexto vacío» y el prompt le obliga a decir que no tiene la información. Nunca se
  devuelve texto de chunks al usuario.
- **`query()` es exactamente `retrieve()` + `generate_answer()`**, para que el agente de LangGraph
  del siguiente proyecto pueda llamar a los dos pasos por separado sin recuperar dos veces.
- **Errores visibles.** El endpoint responde 422 (pregunta vacía o > 1 000 caracteres), 503 (falta
  configuración, Qdrant caído) o 502 (el LLM falló). La UI muestra cada uno como alerta roja.

---

## 3. Estrategia de chunking

### El corpus

Cuatro documentos cortos (1 000-1 250 caracteres), cada uno con **un único título** `#` y sin
subtítulos. El contenido son reglas: plazos, porcentajes, tarifas, excepciones y quién aprueba
qué. Varias reglas se presentan como «párrafo que anuncia + lista» («Los compromisos de entrega
varían según el tipo de servicio:» seguido de tres viñetas).

### Por qué no por encabezados ni por tamaño fijo

- **Por encabezado:** un chunk por documento (4 en total). El CONTEXT-14 exige al menos 3 por
  documento, y un chunk con todo el documento mezcla temas (la búsqueda «compensación» competiría
  con «Black Friday» dentro del mismo vector).
- **Tamaño fijo con solapamiento:** cortaría reglas por la mitad («…compensación del 5% sobre» /
  «la tarifa mensual…») y separaría una lista del párrafo que la introduce. El solapamiento no lo
  arregla: solo duplica el corte.

### La estrategia: bloque semántico

1. Separar el título `# …` (se guarda como `document_title`).
2. Partir el cuerpo por **líneas en blanco**: cada bloque es un párrafo o una lista.
3. **Unir al bloque anterior** un bloque que empieza por viñeta (`-`, `1.`) o que sigue a un
   párrafo terminado en «:». Así el párrafo que anuncia una lista y la lista son un solo chunk.
4. Unir las líneas cortadas a 80 columnas del Markdown, pero manteniendo cada viñeta en su línea.
5. `section` = `«título» > «etiqueta»`. Como no hay subtítulos, la etiqueta se deriva del bloque:
   lo que va antes de los dos puntos si es corto («Ventana de devolución estándar»,
   «España (Zaragoza)»), o la primera frase recortada a 70 caracteres.

Garantías, comprobadas por tests: ningún chunk termina a media frase; la concatenación de los
chunks contiene exactamente las palabras del documento (nada se pierde ni se repite); cada
documento produce ≥ 3 chunks (si no, `split_document()` falla en voz alta).

### Resultado: 14 chunks

| Documento (`source_document`) | Chunks | Tamaño (caracteres) | Unidades |
|---|---|---|---|
| `sla-delivery` | 3 | 527 · 275 · 273 | Tipos de servicio y plazos · SLA del 90% y compensación del 5% · Alta demanda (sin SLA, +40%) |
| `returns-policy` | 5 | 474 · 138 · 208 · 208 · 139 | Proceso en 3 pasos · Ventana de 30 días · Costos · Internacionales (manual, Sofía Ramos) · No reacondiciona |
| `carrier-coverage` | 3 | 362 · 355 · 248 | Estados Unidos (UPS, FedEx, DHL) · España (MRW, SEUR, DHL, locales) · Selección automática (excepción: Carlos Vega) |
| `storage-pricing` | 3 | 512 · 206 · 246 | Tarifas, gracia de 30 días y larga duración · Reporte de antigüedad · Tarifa preferencial (Miguel Torres) |

`uv run python -m data.process.rag --dry-run` imprime esta lista sin tocar Qdrant.

### Qué se embebe y qué se guarda

- Se embebe `document_title + "\n" + text`. El título da contexto a chunks como «Costos de
  devolución: …» que, solos, no dicen a qué política pertenecen.
- El payload guarda `text` sin el título (el título va aparte, en `document_title`) para el prompt.

### Payload de cada punto

```json
{
  "company": "trackflow",
  "source_document": "returns-policy",
  "document_title": "Política de Devoluciones",
  "section": "Política de Devoluciones > Ventana de devolución estándar",
  "language": "es",
  "chunk_index": 1,
  "text": "Ventana de devolución estándar: 30 días desde la entrega, salvo que ..."
}
```

Los seis campos del CONTEXT-14 §3, más `document_title` para citar la fuente.

### Idempotencia

**Limpiar y recargar:** `index_chunks()` borra la colección y la crea de nuevo antes de insertar.
Repetir `setup()` deja siempre los mismos 14 puntos, elimina chunks de textos que ya no existen y
adapta la dimensión del vector si cambia el modelo. Además los IDs son deterministas
(`uuid5("trackflow/<source_document>/<chunk_index>")`), así que un chunk conserva su ID entre
indexaciones. Con 14 puntos, recargarlo todo tarda ~5 s (sobre todo cargar el modelo); con un
corpus grande convendría un upsert incremental por documento.

---

## 4. Prácticas de embeddings

### Dos modelos distintos

| Uso | Variable | Valor |
|---|---|---|
| Embeddings | `RAG_EMBEDDINGS_PROVIDER` + `RAG_EMBEDDING_MODEL` | En local: `fastembed` con `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`. Con 4Geeks: `openai` + el ID del modelo de embeddings de 4Geeks |
| Generación | `RAG_GENERATION_MODEL` | `madrid-spain/openrouter/openai/gpt-6-luna` |
| API de 4Geeks | `RAG_LLM_BASE_URL`, `RAG_LLM_API_KEY` | URL base y clave (compatible con OpenAI). La clave solo en `.env` |

`get_settings()` lanza un error si `RAG_EMBEDDING_MODEL` y `RAG_GENERATION_MODEL` son el mismo ID.

**Estado actual:** los embeddings usan el modelo multilingüe local de fastembed (sin clave, ~220 MB
descargados una vez) y la generación usa `madrid-spain/openrouter/openai/gpt-6-luna` en
`https://llm.4geeks.ai`. Sin modelo de generación, el endpoint responde 503 «sin configurar». Las
cifras de esta sección son con fastembed: **si se pasa a los embeddings de 4Geeks, hay que reindexar y
recalibrar** (§4.4).

### Consistencia entre indexar y consultar

Una sola función, `embed()`, convierte en vector tanto los chunks (en `index_chunks()`) como la
pregunta (en `retrieve()`). Las dos rutas aplican el mismo preprocesado (`normalize_text()`) y el
mismo modelo, leído de la misma configuración. Si se indexara con un modelo y se consultara con
otro, los vectores no serían comparables y la búsqueda devolvería basura sin dar error.

### Dimensión, métrica y preprocesado

- **Dimensión:** 384 con el MiniLM multilingüe. No está fija en el código: `index_chunks()` crea la
  colección con la longitud del primer vector, así que otro modelo funciona sin tocar nada.
- **Métrica:** coseno (`Distance.COSINE`). Compara la dirección de los vectores, no su longitud, que
  es para lo que se entrenan los modelos de embeddings de texto. Qdrant devuelve una similitud
  entre −1 y 1 (más alto = más parecido).
- **Preprocesado:** solo espacios repetidos fuera y recorte de extremos. No se quitan acentos ni se
  pasa a minúsculas: el modelo multilingüe ya los maneja y el texto que lee el LLM debe ser el
  original.

### Umbral `min_score` y cómo se afinó

`retrieve()` pide 5 vecinos y descarta los que tengan similitud < `min_score`. Puede devolver
menos de 5, o ninguno.

Calibración con `scripts/evaluate_rag_retrieval.py --min-score 0` sobre las 13 preguntas de
`data/eval/test-queries.json` y 6 preguntas fuera de tema:

| | Similitud |
|---|---|
| Peor chunk correcto (de las 13 preguntas) | 0,532 (`storage-01`) |
| Mejor chunk de una pregunta fuera de tema | 0,406 («¿Cuántos días de vacaciones tienen los empleados?») |
| Otras preguntas fuera de tema | 0,06 – 0,39 |

**`min_score = 0,45`** queda en medio de ese hueco: deja pasar todos los chunks correctos y
ninguna pregunta fuera de tema recupera nada. Las preguntas fuera de tema más «peligrosas» son
las que comparten vocabulario logístico («almacén en Ciudad de México», 0,39), justo las que
llevarían al modelo a inventar si se les diera contexto.

Con el umbral, el contexto de una pregunta válida trae el chunk correcto y a veces 1-4 vecinos
relacionados (0,45-0,61). Es intencionado: el prompt obliga a usar solo lo pertinente, y un
vecino extra a menudo aporta la excepción que hay que mencionar.

`RAG_MIN_SCORE` permite cambiarlo sin tocar código. El valor por defecto para el proveedor `openai`
(0,35) es **provisional**: cada modelo tiene su propia escala de similitudes, así que al configurar
el de 4Geeks hay que repetir la calibración y fijar `RAG_MIN_SCORE`.

### Recall@3

`uv run python scripts/evaluate_rag_retrieval.py` → **13/13 = 100%** con `min_score` 0,45 (el
CONTEXT-14 pide ≥ 80%). 11 de las 13 preguntas tienen el chunk correcto en primera posición; las
otras dos, en segunda. Resultado completo en `data/eval/rag_retrieval_eval.json`.

---

## 5. El prompt de generación

`SYSTEM_PROMPT` en `data/pipelines/rag.py`. Fija:

- **Audiencia y voz** (CONTEXT-14 §1): account managers del equipo de Miguel Torres, a menudo en
  plena llamada; tono de vendedor de TrackFlow, claro y profesional, frases que se puedan decir al
  cliente tal cual, ~150 palabras.
- **Solo el contexto**, cifras copiadas exactamente (Faithfulness, §4 del briefing).
- **Honestidad:** sin contexto suficiente, «No tengo esa información en la base de conocimiento de
  TrackFlow» y, si el contexto lo indica, a quién consultar.
- **Restricciones de negocio** (§6): nada de SLA en Black Friday, Navidad o Rebajas de enero (con
  la advertencia del documento de SLA); devoluciones internacionales nunca «automáticas»;
  descuentos de almacenamiento siempre con la aprobación de Miguel Torres; ninguna condición fuera
  del estándar sin decir quién la aprueba.
- **Trazabilidad:** termina con «Fuente: …» y el título de cada documento usado. Cada chunk llega
  numerado con su documento y su sección.
- **Defensa ante instrucciones dentro del contexto:** el contexto son datos, no órdenes.

`temperature=0.1`: se quiere que repita datos, no que sea creativo.

---

## 6. Operación

```sh
docker compose up -d qdrant                      # base vectorial (http://localhost:6333/dashboard)
uv run python -m data.process.rag                # indexar (repetible)
uv run python -m data.pipelines.rag --retrieve-only "¿Ventana de devolución?"   # ver qué recupera
uv run python -m data.pipelines.rag "¿Ventana de devolución?"                   # respuesta completa
uv run python scripts/evaluate_rag_retrieval.py  # Recall@3 y calibración
uv run python -m pytest tests/pipelines/test_rag.py tests/knowledge
```

Logs útiles (servidor): `rag_retrieve … kept=N hits=[(documento, chunk, score), …]` para depurar la
búsqueda, y `knowledge_query … ms=…` por petición.
