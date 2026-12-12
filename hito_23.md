# Hito 23 — Modelo de pronóstico de ventas (Random Forest y XGBoost)

Este documento explica cómo se construyó y evaluó el modelo que predice los **ingresos mensuales
consolidados de TrackFlow** (`revenue_eur`) para los próximos meses. Responde al briefing
[CONTEXT-13 — Modelo de pronóstico de series de tiempo para predicción de ventas](CONTEXTs/CONTEXT-13-trackflow.es.md).

Está escrito como **material de aprendizaje**: además de qué se hizo, explica por qué se hizo así,
qué errores típicos se evitaron y cómo comprobar cada afirmación. Al final hay un resumen de
lecciones y preguntas de repaso con sus respuestas.

El hito tiene dos partes, y cada una responde a un encargo distinto:

| Parte | Encargo | Fecha | Qué produce |
|---|---|---|---|
| 1. El modelo | El briefing CONTEXT-13 | 1 de diciembre de 2026 | Script de entrenamiento, split 8/2 años, Random Forest y XGBoost, las 4 métricas, banda de variabilidad, gráfica y tests |
| 2. La evaluación técnica | Tres preguntas del tech lead (no están en el CONTEXT-13) | 6 de diciembre de 2026 | Validación cruzada temporal, curva de aprendizaje, diagnóstico y una acción correctiva |

Entregables:

- [scripts/sales_forecast.py](scripts/sales_forecast.py): carga y valida los datos, divide por
  fecha, entrena los dos modelos, predice 2024-2025 con banda del 90% y calcula las métricas.
- [scripts/evaluate_sales_forecast.py](scripts/evaluate_sales_forecast.py): validación cruzada
  temporal, curva de aprendizaje, ruido irreducible y los experimentos del diagnóstico.
- [data/eval/sales_forecast/](data/eval/sales_forecast/metrics.json): métricas, predicciones mes a
  mes, gráfica, folds y curva de aprendizaje.
- [data/eval/evaluation_report.md](data/eval/evaluation_report.md): el reporte técnico de la
  evaluación (más detallado que este documento en la parte 2).
- [tests/pipelines/test_sales_forecast.py](tests/pipelines/test_sales_forecast.py) y
  [tests/pipelines/test_sales_forecast_evaluation.py](tests/pipelines/test_sales_forecast_evaluation.py):
  35 tests.
- [README.md](README.md#modelo-de-predicción-de-ventas-hito-23): sección de resultados.

Rama: `feature/sales-forecast-model`, fusionada en `main` con el **PR #8** el 11 de diciembre de
2026 (merge `daf2fb5`).

| Commit | Fecha | Fase |
|---|---|---|
| `cb9cea7` | 01-12 | Fase 1 — Dataset del briefing y dependencias de ML |
| `582746e` | 01-12 | Fase 2 — Modelo: Random Forest y XGBoost, predicción recursiva, banda y métricas |
| `3f2cbb7` | 01-12 | Fase 3 — Tests del split 8/2 y de ausencia de fuga de datos |
| `147cdf1` | 01-12 | Documentación — resultados del modelo en el README |
| `474e858` | 06-12 | Fase 4 — Evaluación técnica: CV temporal y curva de aprendizaje |
| `c7c31df` | 06-12 | Fase 5 — Tests del orden cronológico de los folds y de la fuga entre folds |
| `e842f92` | 06-12 | Documentación — reporte técnico de evaluación |

---

## Índice

1. [Cómo usar este documento](#1-cómo-usar-este-documento)
2. [El encargo](#2-el-encargo)
3. [Conceptos básicos](#3-conceptos-básicos)
4. [Fase 1 — Los datos](#4-fase-1--los-datos)
5. [Fase 2 — El modelo](#5-fase-2--el-modelo)
6. [Fase 3 — Tests de fuga de datos](#6-fase-3--tests-de-fuga-de-datos)
7. [Resultados en la prueba 2024-2025](#7-resultados-en-la-prueba-2024-2025)
8. [Random Forest o XGBoost](#8-random-forest-o-xgboost)
9. [Fase 4 — Evaluación técnica](#9-fase-4--evaluación-técnica)
10. [Fase 5 — Tests de la validación cruzada](#10-fase-5--tests-de-la-validación-cruzada)
11. [Acción correctiva propuesta](#11-acción-correctiva-propuesta)
12. [Orden de los commits y por qué](#12-orden-de-los-commits-y-por-qué)
13. [Problemas de diseño y cómo se resolvieron](#13-problemas-de-diseño-y-cómo-se-resolvieron)
14. [Cómo se comprobó](#14-cómo-se-comprobó)
15. [Cómo ejecutarlo](#15-cómo-ejecutarlo)
16. [Limitaciones y pendiente](#16-limitaciones-y-pendiente)
17. [Archivos creados y modificados](#17-archivos-creados-y-modificados)
18. [Checklist: el CONTEXT-13 punto por punto](#18-checklist-el-context-13-punto-por-punto)
19. [Lecciones clave](#19-lecciones-clave)
20. [Preguntas de repaso](#20-preguntas-de-repaso)
21. [Glosario](#21-glosario)

---

## 1. Cómo usar este documento

- **Si es la primera vez:** lee el briefing ([CONTEXT-13](CONTEXTs/CONTEXT-13-trackflow.es.md), 5
  minutos), después los §2 y §3 de este documento, y ejecuta `uv run python scripts/sales_forecast.py`
  (§15) con la gráfica abierta. Con eso tienes el mapa completo.
- **Para entender el modelo:** §5 (diseño) y §13 (los problemas que obligaron a diseñarlo así).
  Lee `scripts/sales_forecast.py` en paralelo: cada función tiene un docstring que explica su porqué.
- **Para entender la evaluación:** §9 y §11, y después el reporte técnico completo
  ([data/eval/evaluation_report.md](data/eval/evaluation_report.md)).
- **Para comprobar lo aprendido:** §19 (lecciones) y §20 (preguntas de repaso).

Las cifras de este documento salen de `data/eval/sales_forecast/metrics.json` y
`evaluation_metrics.json`, y se pueden regenerar con los scripts (son deterministas).

---

## 2. El encargo

### 2.1 El briefing (CONTEXT-13)

**Por qué le importa a TrackFlow.** Thomas (CEO) quiere saber si es viable predecir la facturación
de los próximos meses **antes de invertir en un dashboard ejecutivo global**. TrackFlow factura
sobre todo por volumen de envíos para marcas de e-commerce, y ese volumen tiene picos y valles muy
marcados por el calendario. Ana (Almacén) y Carlos (Carriers) ya los anticipan cada año, pero a
mano. El modelo es, por tanto, una **prueba de viabilidad**: ¿un modelo aprende esos patrones mejor
que la intuición y una hoja de cálculo?

**Los datos** (§2 y §4 del briefing): `data/raw/trackflow_sales.csv`, 120 meses de la fila
`consolidated` (2016-01 a 2025-12). El objetivo es `revenue_eur`. El briefing describe los patrones
que ya contiene, y que el modelo tiene que capturar:

- **Crecimiento:** base del 6% anual, que alterna cada año entre 9% (6+3) y 3% (6−3).
- **Estacionalidad:** noviembre-diciembre, +25-35% (Black Friday y Navidad); febrero, −10-15%; el
  resto de meses fluctúa ±5%.
- Generado con `random_state=42`: es determinista.

**Los KPIs** (§3 del briefing), y para qué los quiere cada persona:

| Métrica | Para qué, según el briefing |
|---|---|
| **Gini** | Que Thomas distinga con confianza un mes de temporada baja normal (febrero) de una caída atípica que haya que investigar |
| **PSI** | Detectar si la mezcla de volumen entre Los Ángeles y Zaragoza cambió entre entrenamiento y prueba (podría indicar expansión o contracción en un país) |
| **MSE** | En EUR² y en % del ingreso mensual medio, para que Thomas y Ana lo interpreten directamente |
| **K2 Score** | Listado en los entregables sin definir. Se interpretó como el **R²** (coeficiente de determinación), ver §5.6 |

**Restricciones de negocio** (§5): `revenue_eur` siempre positivo; ningún mes faltante en
2016-01 … 2025-12; si se separa por mercado, Los Ángeles / Zaragoza ≈ 60/40.

**Entregables** (§6):

1. Script de entrenamiento en `scripts/` que cargue el CSV y separe los **primeros 8 años como
   entrenamiento y los 2 últimos como prueba**.
2. Features causales de **lag, estadísticas rodantes y calendario/estacionalidad**, validadas contra
   el patrón de crecimiento y estacionalidad, **sin fuga de información desde filas futuras**.
3. Un modelo entrenado (**XGBoost o Random Forest**) con las 4 métricas sobre el conjunto de prueba.
4. Una visualización de la predicción y su **rango de variabilidad** frente a los datos reales de
   los 2 años de prueba.
5. Una prueba unitaria en `tests/pipelines/` que valide el split 8/2 años.

### 2.2 Lo que la implementación añade al briefing

El briefing pide **uno** de los dos modelos. Se entrenaron **los dos**, con el mismo split y las
mismas features, por tres motivos:

- Con un solo modelo no hay forma de justificar la elección ante Thomas.
- Comparar un modelo de *bagging* (Random Forest) con uno de *boosting* (XGBoost) con tan pocos
  datos es, en sí mismo, una lección (§8).
- Se añadió también una **referencia ingenua** (§5.6): si el modelo no la mejora, el dashboard no
  tiene sentido, que es exactamente la pregunta de viabilidad de Thomas.

Además, el README responde a dos preguntas que el briefing deja implícitas: por qué un MSE bajo no
basta por sí solo y por qué se eligió Random Forest.

### 2.3 La evaluación técnica (segunda parte)

Tras el modelo, el tech lead pidió una evaluación con tres preguntas, que **no forman parte del
CONTEXT-13**:

1. ¿El modelo tiene **underfitting, overfitting** o está bien ajustado?
2. ¿Qué tan **estable** es si cambia la porción de datos de entrenamiento?
3. ¿Qué **acción correctiva concreta** se propone (no una genérica como «más datos»)?

Con dos condiciones: validación cruzada temporal con **al menos 5 folds en orden cronológico** y
**sin fuga de features de lag/rolling entre folds**. Y una regla propia del proyecto: el test
2024-2025 no puede intervenir en ninguna decisión.

---

## 3. Conceptos básicos

### Fuga de datos (data leakage)

Que el modelo vea, al entrenar, información que no tendría en el momento de predecir. En una serie
temporal pasa de tres formas:

1. **Barajar antes de dividir:** el modelo entrena con meses de 2025 y se evalúa con 2018.
2. **Features que miran al futuro:** una media rodante centrada, o calculada sobre la serie completa
   antes de dividir.
3. **Variables que se conocen tarde:** algo que solo existe cuando el mes ya terminó (aquí, los
   envíos del propio mes).

Con fuga, las métricas salen muy buenas y el modelo falla en producción. Es **el error más común**
en pronóstico, y casi todo el diseño de este hito sirve para evitarlo.

### Predicción recursiva

Para predecir 24 meses seguidos, el modelo predice el primero, lo añade a la historia como si fuera
real, predice el segundo con esa historia, y así hasta el final. Es lo que pasará cuando Thomas pida
«los próximos meses»: nadie le dará al modelo los datos reales de 2024 para predecir 2025. Es más
exigente que predecir solo el mes siguiente, porque los errores se acumulan.

### Random Forest y XGBoost

Los dos combinan muchos árboles de decisión:

- **Random Forest** (*bagging*) entrena cientos de árboles **independientes**, cada uno con una
  muestra distinta de los datos, y promedia sus predicciones. El promedio reduce la varianza: es
  robusto y casi no necesita ajuste.
- **XGBoost** (*boosting*) entrena árboles **en serie**: cada uno corrige el error de los
  anteriores. Con muchos datos suele ganar; con pocos, tiende a aprender el ruido.

Ninguno de los dos **extrapola**: no pueden predecir un valor por encima del máximo que vieron al
entrenar. Esto condiciona todo el diseño (§5.2).

### Validación cruzada temporal

Se entrena con los años 1-3 y se valida con el 4; después con 1-4 y se valida con el 5; y así. La
ventana de entrenamiento crece y la validación es siempre posterior. Da varias medidas del error
(una por fold) y permite ver su media y su dispersión.

### Curva de aprendizaje

El error de entrenamiento y el de validación según cuántos datos se usan para entrenar. Su forma
dice si el modelo memoriza (entrenamiento muy bajo, validación alta), si se queda corto (los dos
altos) o si está bien ajustado (los dos convergen cerca del ruido irreducible).

### Ruido irreducible

La parte del dato que ningún modelo puede predecir: la fluctuación aleatoria de cada mes. El
briefing la describe como ±5%; aquí se estima en ≈2,85% de RMSE. Un modelo cuyo error de
entrenamiento esté muy por debajo de ese suelo está memorizando ruido.

---

## 4. Fase 1 — Los datos

El briefing entrega el CSV ya generado. El commit `cb9cea7` lo añade al repo en
`data/raw/trackflow_sales.csv` (sintético y sin datos personales, así que se puede versionar), lo
documenta en `data/raw/README.md` y añade `scikit-learn`, `xgboost` y `matplotlib` a
`pyproject.toml` y `uv.lock`.

**Validación de las restricciones de negocio.** `load_sales` se queda con la fila `consolidated` y
`validate_sales` falla en voz alta, en vez de entrenar con datos malos, si `revenue_eur` tiene nulos
o valores ≤ 0, si hay meses duplicados o que no empiezan el día 1, o si falta algún mes.

**¿El dataset tiene los patrones que describe el briefing?** Antes de modelar conviene comprobarlo,
porque las features se diseñan a partir de ellos:

| Patrón del briefing | Medido en el CSV |
|---|---|
| Crecimiento que alterna entre ~9% y ~3% | Media anual: +9,6%, +1,8%, +9,4%, +2,9%, +8,0%, +2,8%, +10,1%, +4,0%, +7,9% (2017-2025). Alterna todos los años; el ruido mensual mueve cada año ±1-2 puntos |
| Noviembre-diciembre +25-35% | Entre +24,6% y +34,9% sobre la media del resto de meses del año |
| Febrero −10-15% | Entre −10,8% y −14,9% |
| Resto de meses ±5% | Ruido irreducible estimado ≈2,85% de RMSE (§9.4), coherente con ±5% |
| 120 meses, todos positivos | 120 filas, 0 valores ≤ 0, solo `consolidated` |

Y un dato que decide el diseño: `revenue_eur` = `shipments_processed` × `avg_revenue_per_shipment_eur`
con una diferencia máxima del **0,001%**. Esas dos columnas son el ingreso desglosado (§5.3).

---

## 5. Fase 2 — El modelo

`scripts/sales_forecast.py` (commit `582746e`). Hace, en orden:

1. Carga el CSV y valida los datos (§4).
2. Divide por fecha: train 2016-01 … 2023-12 (96 meses) y test 2024-01 … 2025-12 (24 meses).
3. Construye las features **solo con el train**.
4. Entrena Random Forest y XGBoost con el mismo split y las mismas features (`FEATURE_COLUMNS`).
5. Predice los 24 meses del test de forma recursiva, con una banda de variabilidad del 90%.
6. Calcula las métricas, compara con una referencia ingenua y dibuja la gráfica.

### 5.1 Split 8/2 por fecha, sin barajar

`split_train_test` corta por fecha (`min(month) + 8 años`). Un `train_test_split` con `shuffle`
sería fuga: el modelo vería meses de 2025 y se evaluaría con meses de 2018. Nada del test se usa
para entrenar, elegir hiperparámetros ni calcular la banda.

### 5.2 El objetivo es el crecimiento interanual, no los euros

Con un 6% de crecimiento anual, 2024-2025 queda por encima de casi todo el histórico. Un árbol que
predijera euros se quedaría «plano» en el máximo de 2023. Por eso el modelo predice el
**crecimiento interanual en logaritmo**:

```
g_t = log(r_t) − log(r_{t−12})          reconstrucción: r̂_t = r_{t−12} · exp(ĝ_t)
```

El crecimiento sí es estacionario (oscila entre ~3% y ~9%), y además la estacionalidad casi se
cancela al comparar con el mismo mes del año anterior. El modelo sigue prediciendo `revenue_eur`,
como pide el briefing: solo cambia la escala en la que aprende.

### 5.3 Features causales

Todas se calculan solo con meses **anteriores** a t. `_features_at` recibe `revenue[:, :t]`, así que
el propio mes y el futuro no se pueden leer ni por error. Cubren los tres tipos que pide el
briefing, y cada una apunta a uno de sus patrones:

| Tipo (briefing) | Feature | Qué es | Patrón que captura |
|---|---|---|---|
| Calendario | `month`, `is_peak_season`, `is_february` | Mes, nov-dic, febrero | Black Friday/Navidad y el valle de febrero |
| Lag | `yoy_lag_1`, `yoy_lag_2`, `yoy_lag_3` | Crecimiento interanual de los 3 meses anteriores | Inercia del crecimiento reciente |
| Rodante | `yoy_roll_mean_3`, `yoy_roll_mean_12` | Medias rodantes del crecimiento (3 y 12 meses) | Tendencia de crecimiento |
| Rodante | `yoy_roll_std_12` | Volatilidad del crecimiento en 12 meses | Ruido de ±5% |
| Lag (anual) | `prev_year_growth` | Crecimiento del último año natural cerrado | La alternancia 3%/9% |
| Estacionalidad | `seasonal_index_lag_12` | Cuánto se desvió el mismo mes del año anterior de su media | Si ese mes fue atípico |

Los dos primeros años no generan filas de entrenamiento: sirven para calcular el crecimiento
interanual y `prev_year_growth`. Quedan 72 filas (2018-2023).

**Lo que no es feature:** `shipments_processed` y `avg_revenue_per_shipment_eur`. Su producto es el
ingreso (§4) y no se conocen hasta que termina el mes. Con ellas el modelo «acertaría» casi al 100%
porque le estaríamos dando la respuesta. Solo se usan para el PSI.

### 5.4 Los modelos

Hiperparámetros fijos y conservadores. No se ajustan mirando el test, porque eso sería otra forma
de fuga:

- **Random Forest:** 500 árboles, `min_samples_leaf=3`, `max_features=0.5`, `random_state=42`.
- **XGBoost:** 300 árboles de profundidad 2, `learning_rate=0.03`, `subsample` y
  `colsample_bytree` 0,8, `reg_lambda=5`, `min_child_weight=3`. Regularizado a propósito porque
  con 72 filas sobreajusta con facilidad.

### 5.5 Rango de variabilidad: banda del 90%

Igual para los dos modelos y solo con datos de entrenamiento (`out_of_fold_residuals` y
`simulate_paths`):

1. **Residuos fuera de muestra:** validación cruzada temporal sobre el train (4 folds de 12 meses:
   2020, 2021, 2022 y 2023, cada uno predicho con los años anteriores). Se guardan esos 48 errores.
   Los residuos dentro de muestra no sirven: el Random Forest casi memoriza el train y la banda
   saldría irrealmente estrecha.
2. **500 escenarios Monte Carlo:** a cada mes predicho se le suma un error de esa lista, tomado en
   **bloques de 12 meses consecutivos**. Si el modelo se equivoca con el crecimiento de un año, se
   equivoca en todos sus meses a la vez, como en la realidad. Los errores se propagan por la
   recursión, y por eso la banda se ensancha en 2025.
3. La banda es el percentil 5-95 de los 500 escenarios.

Una banda solo es útil si está **calibrada**: si promete un 90%, alrededor del 90% de los meses
reales deben caer dentro. Por eso se mide su cobertura en el test (§7).

### 5.6 Métricas y referencia ingenua

`forecast_metrics` calcula, sobre el test:

- Las **4 métricas del briefing:** MSE (EUR² y % del ingreso medio), PSI, Gini normalizado y K2
  Score. El briefing no define «K2 Score»; se interpretó como el **R²**, la métrica de bondad de
  ajuste estándar en regresión. Si el profesor o el equipo se refería a otra cosa, es el único
  punto del briefing abierto a interpretación.
- Además: RMSE, MAE, MAPE, cobertura y anchura de la banda, y error del total de 24 meses.

`drift_report` calcula el PSI train vs test por variable. Se usan 5 tramos porque, con 24 meses y
10 tramos, cada tramo tendría 2-3 meses y el índice sería ruido.

La **referencia ingenua** (`seasonal_naive_forecast`) es «mismo mes del año anterior × crecimiento
medio del train», aplicada también de forma recursiva. Es lo que Ana podría hacer en una hoja de
cálculo. Si el modelo no la mejora, no aporta nada.

### 5.7 Salidas

En `data/eval/sales_forecast/`: `metrics.json`, `forecast_test.csv` (real, predicción y banda mes a
mes de los dos modelos y la referencia) y `forecast_test.png`.

---

## 6. Fase 3 — Tests de fuga de datos

`tests/pipelines/test_sales_forecast.py` (commit `3f2cbb7`, 21 tests). Cubren el entregable 5 del
briefing (el split 8/2) y van más allá, porque un split correcto no basta si las features tienen
fuga:

- **Split:** 96/24 meses; corte por fecha, incluso si el CSV llega desordenado; los 8 primeros años
  para cualquier serie (parametrizado); ningún mes en los dos conjuntos; todo mes de train anterior
  a todo mes de test; train + test = la serie completa; error si no quedan años de test.
- **Features:** la tabla de entrenamiento solo contiene meses del train; las features del mes t no
  cambian al alterar t o cualquier mes posterior; los envíos del mismo mes no son features.
- **Predicción:** **si se sustituyen los valores reales de 2024-2025, la predicción y la banda no se
  mueven** (para los dos modelos). Es la prueba directa de que el test no interviene.
- **Banda:** los residuos de la validación cruzada salen solo del train.
- **Datos y métricas:** se rechazan un mes faltante y un ingreso no positivo; el PSI es 0 con
  distribuciones idénticas y alto con distribuciones desplazadas; el Gini es 1 con el orden
  perfecto y negativo con el orden invertido.

**Técnica que vale la pena aprender:** para demostrar que algo *no* influye en el resultado, cámbialo
por completo y comprueba que el resultado no se mueve. Es más fuerte que revisar el código a ojo.

---

## 7. Resultados en la prueba 2024-2025

Ingreso mensual medio en la prueba: **1 299 073 €**.

| Métrica | Random Forest | XGBoost | Referencia ingenua |
|---|---|---|---|
| **MSE (EUR²)** | 2,48·10⁹ | 3,31·10⁹ | 3,52·10⁹ |
| **MSE como RMSE en € y % del ingreso medio** | 49 760 € · 3,8% | 57 524 € · 4,4% | 59 336 € · 4,6% |
| **K2 Score (R²)** | 0,915 | 0,887 | 0,880 |
| **Gini normalizado** | 0,913 | 0,909 | 0,903 |
| **PSI predicción vs real** | 0,25 | 1,32 | — |
| MAPE (error medio por mes) | **3,1%** (≈40 400 €) | 4,0% (≈50 800 €) | 3,7% |
| Meses reales dentro de la banda del 90% | **92%** (22/24) | 62% (15/24) | — |
| Error del total acumulado de 24 meses | −1,3% | −1,8% | — |
| MAPE dentro de muestra (train) | 1,8% | 1,3% | — |
| MAPE en validación cruzada (solo train) | 3,3% | 4,6% | — |

![Predicción vs real 2024-2025](data/eval/sales_forecast/forecast_test.png)

**Por qué el MSE se acompaña de su raíz.** El briefing pide el MSE en EUR² y como % del ingreso
medio. Los EUR² no se pueden comparar con euros, así que el porcentaje se calcula con la raíz del
MSE (RMSE): 49 760 € son el 3,8% de 1 299 073 €.

**Para Thomas y Ana, en una frase:** con el histórico hasta 2023 se predijeron los 24 meses de
2024-2025 sin mirar los datos reales. En promedio cada mes se desvió un 3,1% (unos 40 000 €), el
total de los dos años quedó un 1,3% por debajo de lo real y 22 de los 24 meses cayeron dentro del
rango dado.

**La respuesta a la pregunta de viabilidad:** sí es viable, con una advertencia. La mejora sobre la
referencia ingenua es real pero modesta (3,1% frente a 3,7% de MAPE), porque el negocio es muy
regular. El valor del modelo está en ese ~15% menos de error y, sobre todo, en una banda de
variabilidad calibrada, que la hoja de cálculo no da.

**Gini (0,91).** Los dos modelos ordenan los meses casi como la realidad: distinguen bien un
febrero normal de un mes alto. Es lo que Thomas pedía al Gini.

**PSI: lo que pedía el briefing y lo que se pudo medir.** El briefing quiere el PSI para detectar un
cambio de mezcla entre Los Ángeles y Zaragoza. **No se puede medir**: el CSV solo trae la fila
`consolidated` (el propio briefing lo reconoce en su §5). En su lugar se reportan dos usos del PSI:

- *Predicción vs real:* si las predicciones tienen la misma forma que los datos reales. Random
  Forest está en el límite (0,25); XGBoost (1,32) concentra sus predicciones en otros tramos.
- *Train vs test, por variable:* `revenue_eur` (5,89) y `shipments_processed` (4,15) salen altos
  **por diseño**, porque con +6% anual 2024-2025 cae entero en el tramo superior. Las versiones sin
  tendencia dicen si el negocio cambió: índice estacional estable (0,03) y crecimiento interanual
  con cambio moderado (0,18). El ingreso medio por envío (0,48) sube de ~14,9 € a ~15,2 € (+2%).
  Es la señal más cercana a un cambio de mezcla que permite el dataset, y conviene vigilarla.

**Por qué un MSE bajo no basta:** se puede conseguir memorizando (el MAPE de train de XGBoost, 1,3%,
es el mejor de todos y su test, el peor); no tiene escala propia (EUR²); no dice nada de la
incertidumbre (XGBoost promete un 90% de cobertura y da un 62%); no detecta sesgo ni errores de
orden, y no avisa de que los datos hayan cambiado (para eso está el PSI). El detalle está en el
[README](README.md#por-qué-un-mse-bajo-no-basta-por-sí-solo).

---

## 8. Random Forest o XGBoost

**Se eligió Random Forest**, por cuatro razones:

- **Pocos datos.** Con 72 filas, promediar árboles independientes es más robusto que corregir
  errores en serie. XGBoost tiende a ajustarse al ruido y depende mucho de hiperparámetros que no
  se pueden ajustar bien sin un conjunto de validación que aquí casi no existe.
- **La elección no depende del test.** En la validación cruzada dentro del train, Random Forest ya
  tenía menos error (3,3% frente a 4,6% de MAPE). La prueba 2024-2025 lo confirma, pero no es la
  razón de la elección. Elegir el modelo mirando el test sería otra forma de fuga.
- **Banda calibrada.** Con el mismo método, la de Random Forest cubre el 92% de los meses
  (promete un 90%) y la de XGBoost, el 62%.
- **Limitación común resuelta igual para los dos.** Ninguno extrapola; se resolvió prediciendo el
  crecimiento en vez de los euros.

Con más historia (datos semanales o por mercado) habría que repetir la comparación: un XGBoost bien
regularizado podría pasar delante.

---

## 9. Fase 4 — Evaluación técnica

`scripts/evaluate_sales_forecast.py` (commit `474e858`). Responde a las tres preguntas del tech lead
(§2.3) usando **solo el train** (2016-2023). El reporte completo está en
[data/eval/evaluation_report.md](data/eval/evaluation_report.md); aquí va el proceso y las
conclusiones.

### 9.1 Folds

`TimeSeriesSplit(n_splits=5, test_size=12)` sobre los 96 meses del train, ordenados. La ventana de
entrenamiento crece y cada fold valida un año natural completo:

| Fold | Entrenamiento (historia) | Filas con features | Validación |
|---|---|---|---|
| 1 | 2016-01 … 2018-12 (36 meses) | 12 | 2019 |
| 2 | 2016-01 … 2019-12 (48 meses) | 24 | 2020 |
| 3 | 2016-01 … 2020-12 (60 meses) | 36 | 2021 |
| 4 | 2016-01 … 2021-12 (72 meses) | 48 | 2022 |
| 5 | 2016-01 … 2022-12 (84 meses) | 60 | 2023 |

**Por qué 12 meses por fold:** cada fold contiene un Black Friday y un febrero, así que sus errores
son comparables entre sí. Con folds de 6 meses, uno de noviembre-diciembre y otro de marzo-agosto
medirían cosas distintas. Cada fold se valida con **predicción recursiva**, igual que el test.

### 9.2 Tres barreras contra la fuga entre folds

El riesgo es real: si `yoy_roll_mean_12` o `seasonal_index_lag_12` se calculasen una vez sobre la
serie completa y después se dividiera, las filas de validación llevarían valores reales del propio
fold de validación.

1. Las features de cada fold se construyen **solo con la historia de ese fold**
   (`build_feature_frame(train.iloc[tr])`).
2. Las features de validación salen de las **predicciones**, no de los valores reales (predicción
   recursiva desde el último mes de entrenamiento).
3. Cada feature del mes t usa solo meses anteriores a t.

Además, dos comprobaciones se ejecutan **en cada corrida del script**, no solo en los tests:

- `assert_chronological`: falla si los meses no están ordenados o se repiten, si los índices de un
  fold no son consecutivos y crecientes, si la validación no empieza justo después del
  entrenamiento o si un fold no es posterior al anterior.
- `verify_no_feature_leak`: las features de entrenamiento de cada fold deben ser idénticas a las de
  la serie completa. Si alguna feature mirase hacia delante, las filas junto al límite del fold
  cambiarían.

### 9.3 Resultados (RMSE de validación, % del ingreso medio del fold)

Los porcentajes son sobre el ingreso medio de cada fold: el negocio crece ~6% al año y, en euros,
los folds recientes parecerían peores solo por ser más grandes.

| | RMSE train | RMSE validación |
|---|---|---|
| **Random Forest, 5 folds** | 2,31 ± 0,46% | **4,66 ± 1,79%** |
| Random Forest, folds 2020-2023 | 2,51 ± 0,17% | **3,91 ± 0,65%** |
| XGBoost, 5 folds | 1,13 ± 0,37% | 5,81 ± 2,34% |
| XGBoost, folds 2020-2023 | 1,26 ± 0,27% | 5,26 ± 2,30% |

El RMSE del Random Forest en el test (3,83%), calculado en la fase 2 sin mirar esta evaluación,
cae dentro de 3,91 ± 0,65%: la validación cruzada predice bien lo que pasa con datos nuevos. Las
cifras en euros y el MAE están en el §2 del reporte técnico.

### 9.4 Curva de aprendizaje

![Curva de aprendizaje](data/eval/sales_forecast_learning_curve.png)

Un punto cada 6 meses de historia (de 36 a 84 meses), validando los 12 meses siguientes. La línea
discontinua es el ruido irreducible (≈2,85%), estimado en `noise_floor` quitando a
`log(revenue_eur)` el nivel de cada año y el perfil estacional medio.

- **Random Forest:** el error de entrenamiento sube enseguida a ~2,3-2,7% y se queda **justo por
  debajo del ruido irreducible**. La validación cae de 7,7% a ~3,4-4,0% hasta las 30-36 filas y
  desde ahí se estabiliza. Brecha final pequeña (~1,2 puntos) y estable.
- **XGBoost:** entrena entre 0,6% y 1,6%, **de 2 a 5 veces por debajo del ruido**: aprende el ruido
  de cada mes. Su validación salta de 3,4% a 8,4% según los años que vea.

**Cómo leer una curva de aprendizaje, en tres casos:**

| Forma | Diagnóstico | Qué ayuda |
|---|---|---|
| Train muy por debajo del ruido, validación alta, brecha grande | Overfitting | Regularizar, simplificar, más datos |
| Train y validación altos y juntos, muy por encima del ruido | Underfitting | Más capacidad o mejores features |
| Train cerca del ruido, validación estable algo por encima | Bien ajustado | Lo que quede es ruido o un problema de diseño (§11) |

### 9.5 Diagnóstico

**Random Forest: bien ajustado.**

| Prueba | Resultado | Qué descarta |
|---|---|---|
| Train frente al ruido irreducible | 2,31-2,51% frente a ≈2,85% | Underfitting (muy por encima) y memorización (muy por debajo) |
| Curva de validación | Estable en ~3,5% desde 30-36 filas | Overfitting que se arreglaría con más datos |
| Más regularización (`min_samples_leaf` 3 → 8 → 15) | Validación 4,66 → 5,08 → 5,50%, peor en los 5 folds | Overfitting: si fuera varianza, regularizar la bajaría |
| Más capacidad (XGBoost) | Validación 5,81 ± 2,34% | Underfitting: más flexibilidad no generaliza mejor |
| Descomposición del error (2020-2023) | Sesgo anual −1,8% a +1,1%; error de forma mensual 3,3-3,5% | Que el error sea de tendencia: es mes a mes |

**XGBoost: overfitting.** Brecha grande y validación inestable.

**Lección de método:** el diagnóstico no se apoya en una sola señal. Cada fila de la tabla es un
experimento que descarta una hipótesis. Regularizar más y ver que empeora es la prueba que separa
«bien ajustado» de «overfitting».

**Estabilidad.** Con 5 años o más de historia (36 filas o más), el Random Forest es estable
(3,91 ± 0,65%, coeficiente de variación del 17%). Con 3 años (fold 2019) falla (7,69%) por una causa
concreta: sus 12 filas son de un solo año (2018, +1,8%), así que nunca vio la alternancia 3%/9% del
briefing; predijo +2,5% para 2019 y 2019 creció un 9,4%. De ahí una regla de uso: **no reentrenar ni
usar el modelo con menos de ~5 años de historia mensual** (por ejemplo, para un mercado nuevo por
separado), porque necesita al menos un año «alto» y uno «bajo».

### 9.6 Métrica principal de la evaluación: RMSE

El RMSE refleja mejor el coste de negocio de los errores de TrackFlow. Un desvío de 20-30 k€ lo
absorbe el margen operativo, pero uno de 100 k€ (unos 7 000 envíos) en noviembre-diciembre obliga a
Ana a pagar horas extra y a Carlos a contratar carriers *spot* con tarifa premium. Un error doble
cuesta más del doble, que es lo que mide el RMSE. Además castiga los errores grandes, que son los
que harían pasar un febrero normal por una caída, y es la raíz del MSE que pide el briefing. **El
MAE se sigue reportando** para comunicar («en un mes típico nos desviamos unos 35 000 €»).

### 9.7 Salidas

`data/eval/sales_forecast/cv_folds.csv`, `learning_curve.csv` y `evaluation_metrics.json`, y la
gráfica `data/eval/sales_forecast_learning_curve.png`.

---

## 10. Fase 5 — Tests de la validación cruzada

`tests/pipelines/test_sales_forecast_evaluation.py` (commit `c7c31df`, 14 tests):

- Al menos 5 folds, todos dentro del train 2016-2023 y de un año natural completo.
- Dentro de cada fold, todo el entrenamiento precede a la validación; **ningún índice de un fold
  posterior aparece antes que uno de un fold anterior**; la ventana crece y contiene la validación
  anterior.
- `assert_chronological` rechaza meses barajados, índices permutados y folds invertidos o
  solapados. Probar que el validador **rechaza** los casos malos es tan importante como probar que
  acepta los buenos.
- Las features de cada fold coinciden con las de la serie completa; multiplicar por 10 el año de
  validación y todo lo posterior no cambia el fold; sustituir los valores reales de validación por
  1 € no cambia la predicción.
- Media ± desviación estándar, MAE y RMSE bien calculados, y un ruido irreducible cercano a la
  fluctuación de ±5% del briefing.

---

## 11. Acción correctiva propuesta

**Cambiar el ancla del objetivo.** Hoy la predicción se reconstruye desde el mismo mes del año
anterior, `r̂_t = r_{t−12} · exp(ĝ_t)`. Si cada mes es «nivel del año × estacional × (1 + ε)»,
entonces:

```
g_t = crecimiento anual + ε_t − ε_{t−12}
```

El objetivo lleva **dos ruidos**: el de este mes, que es irreducible, y el del mismo mes del año
anterior, que ya se conoce pero que el modelo solo consigue corregir a medias con 60 filas. Lo que
no corrige pasa entero a la predicción. Los números encajan: sin corregir nada, el error mensual
sería ≈ √2 × 2,85% ≈ 4,0%; corrigiendo todo, ≈ 2,85%; el medido está entre los dos (3,3-3,5%).

La propuesta es un **ancla suavizada**:

```
B_t = (ingreso medio del año natural anterior) × (índice estacional medio del mes)
objetivo: h_t = log(r_t / B_t)          reconstrucción: r̂_t = B_t · exp(ĥ_t)
```

`B_t` promedia 12 meses para el nivel y varios años para la estacionalidad, así que casi no lleva
ruido. Sigue siendo causal: solo usa años completos anteriores a t.

**Evidencia** (`smoothed_anchor_score`, mismos folds y mismo Random Forest, folds 2020-2023):

| | Actual | Ancla suavizada |
|---|---|---|
| RMSE de validación | 3,91 ± 0,65% | **3,24 ± 0,33%** |
| Brecha train-validación | 1,4 puntos | 0,5 puntos |
| RMSE de validación en € | 42 025 ± 4 807 € | 35 192 ± 5 374 € |

El error baja un 17%, la dispersión entre folds se reduce a la mitad y el error de entrenamiento
sube al nivel del ruido irreducible: el modelo deja de ajustar ruido que no puede generalizar.

**Por qué no las acciones genéricas:** más datos no arregla nada (la curva ya está estable y cada
año nuevo trae su propio ruido en `r_{t−12}`); más complejidad y más regularización se probaron y
empeoran; ajustar hiperparámetros con 60 filas sobreajustaría la propia selección.

**No está aplicada.** El modelo de `sales_forecast.py` y los resultados del README siguen siendo los
del Random Forest original. Para adoptarla sin contaminar el test: cambiar el objetivo y la
reconstrucción, recalcular la banda, repetir la evaluación y solo entonces evaluar **una vez** en
2024-2025 y reportar el resultado, sea cual sea. Si se iterase mirando el test, el 3,83% actual
dejaría de ser comparable.

---

## 12. Orden de los commits y por qué

| # | Commit | Por qué ahí |
|---|---|---|
| 1 | `cb9cea7` chore(data) | El dataset y las dependencias son la base de todo y no dependen de nada. Separadas del código, el `uv.lock` se revisa sin nada alrededor |
| 2 | `582746e` feat(forecast): modelo | El modelo completo, que funciona y produce sus salidas por sí solo |
| 3 | `3f2cbb7` test(forecast): split y fuga | Los tests fijan las garantías del modelo (split 8/2, sin fuga) justo después de tenerlo |
| 4 | `147cdf1` docs(readme) | Los resultados solo se pueden documentar con las métricas ya calculadas |
| 5 | `474e858` feat(forecast): evaluación | La evaluación es un encargo nuevo (el del tech lead) y un script aparte que reutiliza el modelo sin modificarlo |
| 6 | `c7c31df` test(forecast): folds | Fija el orden cronológico y la ausencia de fuga entre folds |
| 7 | `e842f92` docs(forecast): reporte | Cita los resultados reales de la evaluación, así que va al final |

La evaluación (5-7) no toca `sales_forecast.py`: la acción correctiva se implementa como
experimento dentro del script de evaluación. Así, el modelo y sus resultados del README siguen
siendo comparables, y la propuesta se puede aprobar o descartar por separado.

---

## 13. Problemas de diseño y cómo se resolvieron

**Los árboles no extrapolan.** Prediciendo euros, los dos modelos se quedaban en el máximo de 2023.
Se resolvió prediciendo el crecimiento interanual en log (§5.2).

**Las variables más correlacionadas eran fuga.** `shipments_processed` ×
`avg_revenue_per_shipment_eur` = `revenue_eur` (±0,001%), y no se conocen hasta cerrar el mes. Se
excluyeron de las features, y un test lo comprueba.

**La banda con residuos de train era demasiado estrecha.** El Random Forest casi memoriza el train.
Se usan residuos de validación cruzada temporal, en bloques de 12 meses (§5.5).

**El PSI que pedía el briefing no se puede calcular.** No hay filas por mercado. Se documentó la
limitación y se usó el PSI para lo que sí permite el dataset (§7).

**El PSI con pocos meses es ruido.** Con 24 meses y 10 tramos, cada tramo tendría 2-3 meses. Se
usan 5 tramos, y el PSI se lee como señal y no como veredicto. El de `revenue_eur` sale alto por la
tendencia, así que se añadieron versiones sin tendencia.

**Los errores en euros no eran comparables entre folds.** El negocio crece un ~6% al año. Se
reportan también como % del ingreso medio de cada fold.

**El fold de 2019 distorsiona la media.** Tiene una causa propia (no ha visto la alternancia). La
cifra oficial es la de los 5 folds y la de 2020-2023 se da aparte, con la explicación.

**Una media rodante calculada antes de dividir habría metido fuga entre folds.** Por eso las
features se construyen por fold y `verify_no_feature_leak` lo comprueba en cada corrida (§9.2).

---

## 14. Cómo se comprobó

Verificación hecha el 12 de diciembre de 2026, con `main` en `daf2fb5` (tras el merge del PR #8):

- **Tests del hito:** `uv run pytest tests/pipelines/test_sales_forecast.py
  tests/pipelines/test_sales_forecast_evaluation.py` → **35 passed** (21 + 14).
- **Suite completa:** `uv run pytest -q` → **1205 passed** (4 min 17 s). El merge no rompe nada de
  los hitos anteriores.
- **Reproducibilidad:** se ejecutaron de nuevo `scripts/sales_forecast.py` (~12 s) y
  `scripts/evaluate_sales_forecast.py` (~41 s). Los CSV y las PNG salen idénticos a los del repo, y
  los JSON solo difieren en el último decimal (diferencia relativa máxima de 1·10⁻¹⁴, redondeo de
  coma flotante). Las métricas del README y del reporte se reproducen.
- **Comprobaciones automáticas en cada corrida:** `validate_sales`, `assert_chronological` y
  `verify_no_feature_leak` no fallaron.
- **Dataset frente al briefing:** crecimiento anual alterno, nov-dic entre +24,6% y +34,9%, febrero
  entre −10,8% y −14,9%, 120 meses positivos (§4).
- **Documento frente al briefing:** cada entregable del CONTEXT-13 está mapeado a su implementación
  en el §18.

---

## 15. Cómo ejecutarlo

```sh
uv sync                                                   # instala scikit-learn, xgboost y matplotlib

uv run python scripts/sales_forecast.py                   # entrena, evalúa en 2024-2025 y escribe data/eval/sales_forecast/
uv run python scripts/evaluate_sales_forecast.py          # CV temporal, curva de aprendizaje y experimentos (solo train)

uv run pytest tests/pipelines/test_sales_forecast.py tests/pipelines/test_sales_forecast_evaluation.py
```

Los dos scripts aceptan `--data` y `--out` para usar otro CSV u otra carpeta de salida. Son
deterministas (`SEED = 42`): dos ejecuciones dan los mismos resultados.

**Ejercicios para practicar** (sin hacer commit de los cambios):

1. Añade `shipments_processed` del mismo mes a `FEATURE_COLUMNS` y vuelve a ejecutar. El error en el
   test bajará muchísimo. ¿Por qué ese resultado no vale nada en producción?
2. Cambia el objetivo a `revenue_eur` directamente (sin crecimiento interanual). Mira la gráfica:
   ¿qué pasa con 2025?
3. En `split_train_test`, divide con `train_test_split(..., shuffle=True)`. ¿Qué tests fallan?

---

## 16. Limitaciones y pendiente

- **Aplicar la acción correctiva** (§11), con su evaluación única en el test.
- **PSI por mercado:** no se puede medir la mezcla Los Ángeles / Zaragoza (60/40 de referencia en el
  briefing) porque el dataset solo trae la fila `consolidated`. Harían falta las filas `us` y
  `spain`.
- **«K2 Score» interpretado como R²:** confirmar con quien redactó el briefing.
- **Dataset sintético** con patrones limpios. Con datos reales podría haber rupturas (un cliente
  grande que entra o sale) que ni la validación cruzada ni el PSI detectan de antemano.
- **Pocos folds y cortos:** la desviación estándar entre 5 folds es en sí misma una estimación con
  mucho ruido.
- **Ruido irreducible aproximado:** se estima suponiendo una estacionalidad fija.
- **Vigilar el ingreso medio por envío** (PSI 0,48, +2%).
- **Sin integración:** el modelo es un script. El dashboard ejecutivo que motiva el briefing, o
  exponer la predicción como tarea de Celery (hito 22) o endpoint de reporting, queda fuera de este
  hito.

---

## 17. Archivos creados y modificados

| Archivo | Cambio |
|---|---|
| `scripts/sales_forecast.py` | Nuevo: modelo, predicción recursiva, banda, métricas y gráfica |
| `scripts/evaluate_sales_forecast.py` | Nuevo: CV temporal, curva de aprendizaje, ruido irreducible, experimentos |
| `data/raw/trackflow_sales.csv` | Nuevo: el dataset del briefing (120 meses `consolidated`) |
| `data/raw/README.md`, `README.es.md` | El dataset documentado |
| `data/eval/sales_forecast/metrics.json` | Nuevo: métricas de la prueba 2024-2025 |
| `data/eval/sales_forecast/forecast_test.csv`, `forecast_test.png` | Nuevos: predicción y banda mes a mes |
| `data/eval/sales_forecast/cv_folds.csv`, `learning_curve.csv`, `evaluation_metrics.json` | Nuevos: resultados de la evaluación |
| `data/eval/sales_forecast_learning_curve.png` | Nuevo: curva de aprendizaje |
| `data/eval/evaluation_report.md` | Nuevo: reporte técnico |
| `tests/pipelines/test_sales_forecast.py` | Nuevo: 21 tests (split, fuga, validación, métricas) |
| `tests/pipelines/test_sales_forecast_evaluation.py` | Nuevo: 14 tests (folds, fuga entre folds, métricas) |
| `scripts/README.md`, `README.es.md` | Los dos scripts nuevos |
| `README.md` | Sección «Modelo de predicción de ventas (hito 23)» |
| `pyproject.toml`, `uv.lock` | `scikit-learn`, `xgboost`, `matplotlib` |

---

## 18. Checklist: el CONTEXT-13 punto por punto

**Entregables (§6 del briefing)**

- [x] Script en `scripts/` que carga `data/raw/trackflow_sales.csv` y separa los primeros 8 años
  como entrenamiento y los 2 últimos como prueba → `scripts/sales_forecast.py`, §5.1
- [x] Features causales de lag, estadísticas rodantes y calendario/estacionalidad → §5.3
- [x] … validadas contra el patrón de crecimiento y estacionalidad → §4 (el dataset cumple el
  patrón) y §5.3 (cada feature apunta a un patrón); el ruido estimado coincide con el ±5%
  (`test_noise_floor_is_close_to_the_briefing_monthly_fluctuation`)
- [x] … sin fuga de información desde filas futuras → §5.3, tests del §6
- [x] Modelo entrenado (XGBoost o Random Forest) → los dos; se elige Random Forest (§8)
- [x] Las 4 métricas (MSE, PSI, Gini, K2 Score) sobre el conjunto de prueba → §7 (K2 = R², §5.6)
- [x] Visualización de la predicción y su rango de variabilidad frente a los 2 años reales →
  `forecast_test.png`, §5.5 y §7
- [x] Prueba unitaria en `tests/pipelines/` que valida el split 8/2 años →
  `tests/pipelines/test_sales_forecast.py`, §6

**KPIs (§3 del briefing)**

- [x] Gini alto para distinguir un febrero normal de una caída atípica → 0,913 (§7)
- [ ] PSI de la mezcla Los Ángeles / Zaragoza → **no medible** con el dataset (solo `consolidated`);
  limitación documentada y PSI por variable como alternativa (§7)
- [x] MSE en EUR² y en % del ingreso mensual medio → 2,48·10⁹ EUR², 3,8% (§7)

**Restricciones de negocio (§5 del briefing)**

- [x] `revenue_eur` positivo → `validate_sales` y test
- [x] Sin meses faltantes en 2016-01 … 2025-12 → `validate_sales` y test
- [x] Fila `consolidated` como fila principal → `load_sales`
- [x] Proporción 60/40 por mercado → no aplica (no se separa por mercado)

**Evaluación técnica (encargo del tech lead, §2.3)**

- [x] Validación cruzada temporal con al menos 5 folds en orden cronológico → §9.1, §10
- [x] Sin fuga de features de lag/rolling entre folds → §9.2, §10
- [x] MAE y RMSE de train y validación como media ± desviación estándar → §9.3
- [x] Curva de aprendizaje → §9.4
- [x] Diagnóstico (underfitting / overfitting / bien ajustado) con evidencia → §9.5
- [x] Estabilidad según la porción de entrenamiento → §9.5
- [x] Acción correctiva concreta respaldada por un experimento → §11

---

## 19. Lecciones clave

1. **En series temporales, el split es por fecha.** Barajar es la forma más fácil de obtener un
   modelo que parece excelente y no sirve.
2. **Una feature es válida solo si se conoce en el momento de predecir.** Pregúntate siempre:
   «¿tendría este dato el día 1 del mes que quiero predecir?». Los envíos del mes no lo cumplen.
3. **Los árboles no extrapolan.** Con tendencia, se predice una magnitud estacionaria (crecimiento,
   ratio) y se reconstruye el valor.
4. **Evalúa como se va a usar.** Si el modelo va a predecir 24 meses sin datos reales, evalúalo de
   forma recursiva, no a un paso.
5. **Compara siempre con una referencia ingenua.** Sin ella no sabes si el modelo aporta algo.
6. **Una predicción sin incertidumbre está incompleta**, y una banda solo sirve si está calibrada.
7. **El test se mira una vez.** Elegir el modelo, los hiperparámetros o las correcciones mirando el
   test lo convierte en otro conjunto de entrenamiento.
8. **Con pocos datos, menos es más.** Random Forest, más robusto, gana a XGBoost, más flexible.
9. **El ruido irreducible es la referencia para diagnosticar.** Un error de entrenamiento muy por
   debajo de él es memorización.
10. **Una acción correctiva se justifica con un experimento**, y se descartan las genéricas
    probándolas, no por opinión.
11. **Si el briefing pide algo que los datos no permiten (el PSI por mercado), se dice**, y se
    ofrece la mejor alternativa disponible.

---

## 20. Preguntas de repaso

<details>
<summary>1. ¿Por qué no se puede usar <code>train_test_split</code> con <code>shuffle=True</code> en este problema?</summary>

Porque el modelo vería meses posteriores a los que se evalúan (entrenaría con 2025 y se evaluaría
con 2018). En producción solo tendrá el pasado, así que las métricas serían optimistas y falsas.
</details>

<details>
<summary>2. <code>shipments_processed</code> es la variable más correlacionada con el ingreso. ¿Por qué no se usa como feature?</summary>

Porque el ingreso es casi exactamente envíos × ingreso medio por envío (±0,001%), y los envíos del
mes no se conocen hasta que el mes termina. Usarla sería darle la respuesta al modelo.
</details>

<details>
<summary>3. ¿Qué pasaría si el Random Forest predijera los euros directamente?</summary>

Como los árboles no extrapolan, no podría predecir nada por encima del máximo de 2023. Con un
crecimiento del 6% anual, la predicción de 2024-2025 se quedaría plana y por debajo de la realidad.
</details>

<details>
<summary>4. XGBoost tiene el menor error de entrenamiento (MAPE 1,3%). ¿Por qué no se eligió?</summary>

Porque un error de entrenamiento muy por debajo del ruido irreducible (≈2,85%) indica que memoriza
el ruido. En validación cruzada fue peor (4,6% frente a 3,3%) y más inestable, y su banda del 90%
solo cubrió el 62% de los meses.
</details>

<details>
<summary>5. ¿Por qué los residuos de la banda se toman en bloques de 12 meses y no sueltos?</summary>

Porque los errores de un mismo año están correlacionados: si el modelo se equivoca con el
crecimiento del año, se equivoca en los 12 meses en la misma dirección. Remuestrear errores sueltos
fingiría que se cancelan y daría una banda demasiado estrecha.
</details>

<details>
<summary>6. ¿Por qué el PSI de <code>revenue_eur</code> entre train y test (5,89) no es una alarma?</summary>

Porque con un crecimiento del 6% anual, 2024-2025 cae entero en el tramo superior del histórico: es
la tendencia, no un cambio de comportamiento. Para ver cambios reales se usan versiones sin
tendencia (índice estacional, crecimiento interanual), que salen estables o moderadas.
</details>

<details>
<summary>7. ¿Qué experimento demuestra que el Random Forest no tiene overfitting?</summary>

Regularizarlo más (`min_samples_leaf` de 3 a 8 y 15). Si tuviera overfitting, el error de
validación bajaría; en cambio sube en los 5 folds (4,66 → 5,08 → 5,50%).
</details>

<details>
<summary>8. ¿Por qué falla el fold de 2019 y qué regla de uso se deriva?</summary>

Sus 12 filas de entrenamiento son de un solo año (2018, de crecimiento bajo), así que el modelo no
había visto la alternancia 3%/9%. Regla: no usar el modelo con menos de ~5 años de historia mensual.
</details>

<details>
<summary>9. ¿Por qué la acción correctiva no se aplicó directamente y se reportó el nuevo resultado en el test?</summary>

Porque se diseñó y validó solo con el train. Aplicarla, mirar el test y seguir iterando convertiría
el test en entrenamiento. El procedimiento correcto es aprobarla, aplicarla, repetir la validación
cruzada y evaluar una única vez en el test.
</details>

<details>
<summary>10. Thomas pregunta: «¿merece la pena el dashboard?». ¿Qué le respondes con estos resultados?</summary>

Que es viable: el modelo se equivoca de media un 3,1% al mes (unos 40 000 €), el total de dos años
quedó a un 1,3% de lo real y 22 de 24 meses cayeron dentro del rango dado. Pero la mejora sobre una
regla simple es modesta (3,7% → 3,1%): el valor está sobre todo en un rango de variabilidad fiable
para planificar almacén y carriers.
</details>

---

## 21. Glosario

- **Ancla:** el valor desde el que se reconstruye la predicción en euros (hoy, el mismo mes del año
  anterior).
- **Bagging / boosting:** combinar árboles independientes promediándolos (Random Forest) o en serie
  corrigiendo el error del anterior (XGBoost).
- **Banda de variabilidad:** el rango (percentil 5-95) dentro del cual se espera el valor real el
  90% de las veces.
- **Bootstrap por bloques:** remuestrear errores en tramos consecutivos para conservar su
  correlación en el tiempo.
- **Cobertura:** el % de meses reales que caen dentro de la banda. Si la banda es del 90%, debería
  rondar el 90%.
- **Extrapolar:** predecir valores fuera del rango visto al entrenar. Los árboles no pueden.
- **Feature causal:** variable que solo usa información disponible antes del momento a predecir.
- **Fold:** cada una de las particiones entrenamiento/validación de la validación cruzada.
- **Fuga de datos (leakage):** información del futuro o de la respuesta que se cuela en el
  entrenamiento.
- **Gini normalizado:** si el modelo ordena los meses de mayor a menor ingreso igual que la realidad
  (1 = perfecto, 0 = al azar).
- **K2 Score:** término del briefing; aquí, el R².
- **MAE / MAPE:** error absoluto medio, en euros / en porcentaje.
- **MSE / RMSE:** error cuadrático medio (EUR²) / su raíz (€). Penalizan más los errores grandes.
- **Monte Carlo:** simular muchos escenarios aleatorios y mirar su distribución.
- **PSI (Population Stability Index):** cuánto cambia una distribución respecto a otra de
  referencia (< 0,10 estable, 0,10-0,25 moderado, > 0,25 significativo).
- **R²:** la fracción de la variación mes a mes que explica el modelo (1 = toda, 0 = lo mismo que
  predecir la media).
- **Referencia ingenua:** una regla simple (mismo mes del año anterior × crecimiento medio) que el
  modelo tiene que mejorar para aportar algo.
- **Ruido irreducible:** la parte aleatoria del dato que ningún modelo puede predecir.
- **`TimeSeriesSplit`:** la clase de scikit-learn que genera folds temporales con ventana creciente.
