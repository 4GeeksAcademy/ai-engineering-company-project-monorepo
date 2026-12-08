# Diseño RAG — Brasaland

## Objetivo

Proporcionar un asistente de conocimiento interno para
los gerentes de local, basado exclusivamente en los
documentos oficiales de Brasaland.

## Arquitectura

Documentos oficiales → setup() → chunking → embed()
→ Qdrant → retrieve() → generate_answer() → query()
→ FastAPI → interfaz Next.js.

## Estrategia de chunking

Fragmentación semántica por párrafos y bloques completos.
Se conservan las listas, condiciones y reglas operativas
sin dividir frases ni instrucciones por la mitad.

Documentos indexados:

- Programa de lealtad: 5 chunks.
- Control de desperdicio: 5 chunks.
- Alérgenos del menú: 4 chunks.
- Pedidos a proveedores: 4 chunks.

Total: 18 chunks.

## Embeddings y generación

Modelos proporcionados por 4Geeks:

- Embeddings: madrid-spain/openrouter/perplexity/pplx-embed-v1-0.6b
- Generación: madrid-spain/openrouter/deepseek/deepseek-v4-flash
- Dimensión vectorial: 1024.
- Métrica de distancia: coseno.
- Colección: brasaland_knowledge.
- Umbral de similitud: 0.45.

Se utiliza la misma función embed() para indexar
documentos y transformar las preguntas del usuario.

El preprocesamiento elimina espacios exteriores y
separa los bloques Markdown por líneas en blanco.

El umbral inicial de 0.45 se mantuvo tras obtener
un Recall@3 del 100% en las 12 preguntas evaluadas.
No se ha demostrado que sea el umbral óptimo.

## Idempotencia

Se utilizan identificadores UUID deterministas y una
estrategia de limpiar y recargar la colección.

La segunda ejecución mantuvo exactamente 18 puntos
en Qdrant, sin duplicados.

Esta estrategia está destinada a desarrollo.

## Recuperación y generación

retrieve() recupera los vecinos más próximos y
descarta resultados inferiores al umbral.

generate_answer() construye el prompt y llama al LLM.

query() combina ambas responsabilidades sin duplicarlas.

Cuando no existe contexto suficiente, el asistente
devuelve una respuesta de abstención.

## Restricciones de negocio

- Respuestas en español.
- Voz profesional de un vendedor entrenado.
- Información limitada a los documentos oficiales.
- Prohibición de convertir monedas automáticamente.
- Prohibición de garantizar ausencia de riesgo de alergia.
- Validación adicional contra cifras no recuperadas.

## Integración

Endpoint: POST /knowledge/query

Petición: {"question": "..."}
Respuesta: {"answer": "..."}

La API reutiliza el pipeline sin exponer los vectores,
chunks ni puntuaciones de similitud.

La interfaz Next.js incorpora estados de carga,
errores y estilos para modo claro y oscuro.

## Resultados verificados

- Cuatro documentos oficiales indexados.
- 18 chunks y vectores de 1024 dimensiones.
- Recall@3: 100% (12/12 preguntas).
- Objetivo requerido: 80%.
- Endpoint FastAPI probado con HTTP 200.
- Respuesta de abstención ante una consulta externa.
- Idempotencia: 18 puntos tras repetir la indexación.

El Recall@3 mide recuperación, no garantiza que todas
las respuestas generadas sean correctas.

## Validaciones pendientes

- Confirmación de las pruebas unitarias.
- Prueba de la interfaz en el navegador.
- Validación específica de respuestas sobre alérgenos.
- Revisión y aprobación del Pull Request.

## Validacion final - 8 de diciembre de 2026

- Cinco pruebas unitarias RAG superadas.
- 203 pruebas generales superadas.
- Cobertura global: 91.35%.
- Recall@3: 100% (12/12 preguntas).
- Idempotencia confirmada: 18 puntos.
- Interfaz Next.js validada en navegador.
- Consulta de alergenos validada.
- Integracion completa entre frontend, FastAPI,
  Qdrant y los modelos de IA.

La cobertura global corresponde a los modulos
configurados en pyproject.toml.

Pendiente: verificar modo oscuro, estados de error
en navegador y aprobacion del tech lead.

## Instalacion y ejecucion local

1. Instalar dependencias con uv sync.
2. Consultar docs/rag/rag.env.example.
3. Configurar las variables de entorno y una API Key
   de 4Geeks sin subir credenciales al repositorio.
4. Arrancar Qdrant:

   docker compose up -d qdrant

5. Indexar los documentos:

   uv run python -m data.process.rag

6. Evaluar la recuperacion:

   uv run python -m data.eval.evaluate_rag

7. Arrancar el backend:

   uv run uvicorn services.api.main:app --host 127.0.0.1 --port 8000

8. En otra terminal, arrancar el frontend:

   cd uis/backoffice
   API_URL=http://127.0.0.1:8000 npm run dev -- --hostname 0.0.0.0 --port 3001

9. Abrir la ruta /knowledge del backoffice.

## Validacion ampliada

- 233 pruebas automatizadas superadas.
- Tiempo de ejecucion: 110.34 segundos.
- Cobertura de los modulos configurados: 91.35%.
- Las pruebas de pipelines se incluyen en pytest por defecto.
- Recall@3: 100% en 12 preguntas de evaluacion.
- Plantilla de configuracion sin credenciales privadas.


## Cobertura especifica del pipeline RAG

- Modulo evaluado: data.pipelines.rag.
- Cinco pruebas unitarias superadas.
- Cobertura: 94.12%.
- Tiempo de ejecucion: 4.07 segundos.
- Umbral minimo requerido: 70%.

Las pruebas utilizan mocks de Qdrant y del LLM,
sin depender de servicios externos.

## Seguridad y limitaciones

El endpoint RAG se ha validado en un entorno
privado de desarrollo.

Antes de un despliegue en produccion se requiere
integrar autenticacion JWT, control de acceso
y limites de peticiones.

Las credenciales de los modelos se gestionan
mediante variables de entorno y no se incluyen
en el repositorio.

La validacion numerica reduce el riesgo de
inventar cifras, pero no garantiza por si sola
la fidelidad completa de las respuestas.

## Evaluacion avanzada de respuestas

- 15 preguntas evaluadas.
- 12 preguntas de negocio.
- 3 casos adicionales de robustez y seguridad.
- Coincidencia textual: 91.67%.
- Fidelidad numerica medida: 100%.
- Latencia media: 3.93 segundos.
- Primera prueba de prompt injection superada.
- Advertencia de contaminacion cruzada verificada.

La coincidencia textual no equivale a precision
semantica. La revision humana completa queda pendiente.

## Mejoras de experiencia de usuario

- Cuatro categorias de consulta.
- Preguntas sugeridas interactivas.
- Diseno responsive.
- Estilos para modo claro y oscuro.
- Estados de carga y error.
- Comprobacion TypeScript superada.
