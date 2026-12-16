# Candidate Ranking

## Objetivo único

Evaluar perfiles de candidatos frente a una oferta laboral definida y producir un ranking explicable de candidatos, usando exclusivamente los criterios proporcionados por el responsable de selección.

Esta skill no selecciona ni rechaza candidatos de forma autónoma. Sus resultados son una recomendación para revisión humana.

## Cuándo usar

Usar esta skill para:

- Comparar candidatos sintetizados o extraídos de CVs contra una oferta específica.
- Identificar coincidencias y brechas por criterio.
- Preparar una lista priorizada para que un reclutador revise.

No usar esta skill para:

- Tomar decisiones finales de contratación.
- Inferir atributos sensibles o protegidos no declarados en los criterios.
- Ejecutar llamadas externas o modificar datos en sistemas como el ATS.

## Entradas

| Entrada                   | Tipo             | Obligatoria | Descripción                                                       |
| ------------------------- | ---------------- | ----------- | ----------------------------------------------------------------- |
| `job_profile`             | objeto           | Sí          | Oferta con título, responsabilidades y requisitos.                |
| `candidate_profiles`      | lista de objetos | Sí          | Candidatos con experiencia, formación y habilidades verificables. |
| `ranking_criteria`        | lista            | Sí          | Criterios ponderados y explícitos proporcionados por selección.   |
| `locale`                  | string           | No          | Idioma de salida; por defecto `es-ES`.                            |
| `sensitive_fields_policy` | objeto           | Sí          | Campos sensibles excluidos y reglas de minimización aplicables.   |

### `job_profile`

Debe contener:

- `title`: puesto ofrecido.
- `responsibilities`: lista de responsabilidades evaluables.
- `required_criteria`: criterios imprescindibles.
- `preferred_criteria`: criterios deseables.

### `candidate_profiles`

Cada candidato debe contener:

- `candidate_id`: identificador interno no sensible.
- `experience`: experiencia relevante y verificable.
- `education`: formación relevante.
- `skills`: habilidades declaradas o verificables.
- `source_references`: origen de cada dato utilizado.

### `ranking_criteria`

Cada criterio debe incluir:

- `name`: nombre del criterio.
- `weight`: peso numérico mayor que cero.
- `match_rules`: reglas explícitas de coincidencia.

## Resultado

Devolver un objeto con:

- `ranked_candidates`: candidatos ordenados por puntuación.
- `criteria_evidence`: evidencia encontrada para cada criterio.
- `missing_evidence`: criterios sin evidencia suficiente.
- `confidence`: nivel basado en calidad y completitud de los datos.
- `human_review_required`: siempre `true`.
- `excluded_sensitive_fields`: campos excluidos del análisis.

Cada entrada de `ranked_candidates` debe incluir `candidate_id`, `score`, `ranking_reason`, `advantages`, `gaps` y `review_notes`.

## Proceso

1. Validar que todas las entradas obligatorias estén presentes y sean estructuralmente válidas.
2. Confirmar que los pesos de los criterios suman una base consistente.
3. Comparar cada candidato solo contra criterios laborales documentados.
4. Distinguir evidencia explícita de inferencias o datos ausentes.
5. Producir el ranking con razones trazables a `source_references`.
6. Marcar para revisión humana todos los candidatos.
7. Omitir campos sensibles según `sensitive_fields_policy`.

## Criterios de aceptación

La ejecución se considera aceptada solo si cumple todas estas condiciones:

1. Rechaza entradas obligatorias ausentes o mal formadas sin producir ranking.
2. Evalúa cada candidato contra los mismos criterios y con el mismo método.
3. Incluye al menos una evidencia o una explicación de ausencia por criterio relevante.
4. Explica el cambio entre candidatos usando el peso y la coincidencia de criterios.
5. No incluye decisiones finales de contratación ni afirma que un candidato fue seleccionado o rechazado.
6. Nunca utiliza campos sensibles para modificar el ranking.
7. Marca `human_review_required` como `true` en todos los resultados.
8. Identifica datos insuficientes en lugar de completarlos mediante suposiciones.
9. Mantiene trazabilidad entre cada razón y `source_references`.
10. Devuelve resultados consistentes y reproducibles para las mismas entradas.

## Ejemplo mínimo

```json
{
  "job_profile": {
    "title": "Desarrollador Backend",
    "responsibilities": ["Desarrollar APIs"],
    "required_criteria": ["Python", "FastAPI"],
    "preferred_criteria": ["Docker"]
  },
  "candidate_profiles": [
    {
      "candidate_id": "CAND-001",
      "experience": ["API REST con FastAPI durante 2 años"],
      "education": ["Ingeniería informática"],
      "skills": ["Python", "FastAPI", "Docker"],
      "source_references": ["CV-001"]
    }
  ],
  "ranking_criteria": [
    {
      "name": "Python",
      "weight": 40,
      "match_rules": ["Experiencia demostrada en Python"]
    },
    {
      "name": "FastAPI",
      "weight": 40,
      "match_rules": ["Experiencia demostrada en FastAPI"]
    },
    {
      "name": "Docker",
      "weight": 20,
      "match_rules": ["Experiencia demostrada en Docker"]
    }
  ],
  "locale": "es-ES",
  "sensitive_fields_policy": {
    "excluded_fields": ["edad", "género", "religión", "estado_familiar"],
    "minimize_data": true
  }
}
```
