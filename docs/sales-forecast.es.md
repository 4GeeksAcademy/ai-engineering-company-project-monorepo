# Predicción de ventas de Brasaland

## Alcance y fuentes

El [briefing oficial](https://raw.githubusercontent.com/4GeeksAcademy/ai-engineering-syllabus/main/content/contexts/sales-forecasting/brasaland/brasaland-BRIEFING.es.md) describe 120 meses consolidados. La URL solicitada para los requisitos devuelve 404; se ha consultado el [proyecto oficial vigente de series temporales](https://raw.githubusercontent.com/4GeeksAcademy/ai-engineering-syllabus/main/content/projects/ai-eng-sales-forecasting-timeseries/README.es.md).

La carpeta `data/raw/` está restringida por la política de contenido de la organización en este entorno. El usuario descargó el dataset y comunicó que ejecutó correctamente el entrenamiento oficial desde la terminal; el contenido y la procedencia del archivo no se han podido verificar independientemente aquí.

## Método

El script `scripts/sales_forecast.py` valida columnas, valores, fechas y continuidad mensual. Utiliza 2016–2023 para entrenamiento y 2024–2025 para evaluación. Construye lags de 1, 3 y 12 meses, medias de los 3 y 12 meses anteriores y calendario cíclico. Las predicciones de prueba son recursivas: cada una alimenta el historial siguiente, sin usar ventas observadas de prueba.

Se elige Random Forest por su facilidad de explicación y sus necesidades moderadas de ajuste con solo 84 muestras de entrenamiento tras los lags. Sus árboles no necesitan escalado. El modelo no extrapola fácilmente una tendencia creciente más allá del rango visto y debe evaluarse antes de uso operativo.

MSE se expresa en USD²; RMSE en USD y MAPE en porcentaje. El PSI compara distribuciones de ventas reales entre entrenamiento y prueba usando deciles del entrenamiento y suavizado `1e-6`; valores mayores de 0,25 son una señal orientativa de cambio, no una prueba causal. Gini normalizado mide la calidad de ordenación de ventas reales según la predicción, con empates promediados; 1 es orden perfecto, 0 sin discriminación y -1 orden inverso. MSE por sí solo no mide ni cambios poblacionales ni capacidad de ordenar meses.

La [solución oficial](https://raw.githubusercontent.com/4GeeksAcademy/ai-engineering-syllabus/main/content/projects/ai-eng-sales-forecasting-timeseries/.learn/solution/README.md) define K2 como la prueba de normalidad K² de D'Agostino sobre los residuos de prueba (ventas reales menos predicciones). Se calcula con `scipy.stats.normaltest` y se reportan tanto el estadístico como su p-value. La banda gráfica son percentiles 5 y 95 de los árboles en cada paso, condicionados a la trayectoria central recursiva: no son un intervalo de predicción calibrado y no capturan toda la incertidumbre acumulada.

La descomposición aditiva se ajusta solo al entrenamiento y se guarda como diagnóstico. La gráfica muestra una tendencia creciente y un patrón estacional con descenso en enero y pico en diciembre, coherente cualitativamente con el briefing; no se ha comprobado el cumplimiento de los porcentajes exactos.

## Resultados del entrenamiento oficial

Valores de la ejecución en terminal, cotejados con `reports/sales_forecast/metricas.json`:

| Métrica | Resultado |
|---|---:|
| MSE | 4750530540.975438 USD² |
| RMSE | 68924.09260175601 USD |
| MAPE | 7.752582525079353 % |
| PSI | 9.900316152239887 |
| Gini normalizado | 0.7481090606114237 |
| K2 Score | 8.648669865081443 |
| p-value | 0.013242354227426837 |

El PSI elevado requiere analizar el cambio de distribución entre entrenamiento y prueba antes de utilizar el modelo. El valor depende de los cortes y del suavizado de los bins vacíos, especialmente con muestras pequeñas; no identifica por sí solo la causa del cambio.

Como el p-value es inferior a 0,05, se rechaza la hipótesis nula de normalidad de los residuos al nivel de significación del 5 %. Esto no demuestra por sí solo que exista sesgo.

## Ejecución y evidencia

Con el archivo oficial disponible y autorizado en `data/raw/brasaland_sales.csv`:

```bash
uv sync
uv run python scripts/sales_forecast.py --output reports/sales_forecast
uv run pytest -o addopts= tests/pipelines/test_sales_forecast.py --cov=scripts.sales_forecast --cov-report=term-missing
```

Por defecto, el script guarda los resultados en `docs/evidence/sales-forecast/`. La ejecución comunicada dejó las evidencias en `reports/sales_forecast/`:

- [Métricas](../reports/sales_forecast/metricas.json)
- [Predicciones y ventas reales](../reports/sales_forecast/predicciones.csv)
- [Gráfica de predicciones y banda](../reports/sales_forecast/predicciones.png)
- [Descomposición del entrenamiento](../reports/sales_forecast/descomposicion_entrenamiento.png)
- [Modelo entrenado](../reports/sales_forecast/modelo.joblib)

Se ha comprobado que los cinco archivos están presentes y que el JSON contiene las métricas comunicadas, incluidos K2 y su p-value. La gráfica de prueba muestra ventas reales, predicción recursiva y banda 5–95 de los árboles; los picos reales de diciembre quedan por encima de esa banda. No se han verificado independientemente el dataset ni la ejecución que produjo los archivos.

### Verificación realizada

- En la última comprobación, **12 pruebas aprobadas en 22,81 segundos**, con **87,20 %** de cobertura de sentencias y ramas del script, sobre datos sintéticos. El usuario también confirmó 12 pruebas aprobadas y 87,20 % de cobertura.
- `uv lock --check`: correcto; el árbol de dependencias incluye SciPy, scikit-learn, matplotlib y statsmodels. Pylance no encontró errores sintácticos en el script ni en los tests.
- Limitaciones: restricción de acceso a `data/raw/` y URL original de requisitos inexistente; se utiliza el proyecto oficial vigente enlazado arriba.

### Seguimiento para la presentación — 7 de diciembre de 2026

La ejecución comunicada con el dataset oficial produjo las evidencias y métricas anteriores. `uv lock --check` y `git diff --check` terminaron correctamente. La restricción impide comprobar independientemente la integridad y procedencia del dataset.

La siguiente matriz agrupa en 17 puntos los requisitos del briefing, del proyecto de series temporales y de la solicitud; no es una enumeración oficial independiente.

| # | Requisito | Estado y evidencia |
|---|---|---|
| 1 | Dataset oficial sin modificar | Pendiente de verificar contenido, integridad y procedencia por la restricción. |
| 2 | Columnas del briefing | Validación implementada; ejecución real comunicada como satisfactoria. |
| 3 | Fechas, nulos y ventas positivas | Validación implementada; ejecución real comunicada como satisfactoria. |
| 4 | Serie consolidada mensual completa | Validación de los 120 meses implementada; ejecución real comunicada como satisfactoria. |
| 5 | Descomposición y contraste con el briefing | Gráfica revisada; tendencia y estacionalidad coherentes cualitativamente. Porcentajes exactos no comprobados. |
| 6 | Split cronológico de 8/2 años | Implementado y probado; ejecución real comunicada como satisfactoria. |
| 7 | Lags y estadísticas rodantes | Implementados y probados con datos sintéticos. |
| 8 | Calendario y estacionalidad | Codificación cíclica implementada; patrón revisado cualitativamente. |
| 9 | Features causales sin fuga | Implementadas y probadas sobre datos sintéticos. |
| 10 | Pronóstico recursivo sin ventas futuras reales | Implementado y probado sobre datos sintéticos. |
| 11 | Random Forest y semilla reproducible | Implementados y justificados; entrenamiento real comunicado como satisfactorio. |
| 12 | Tratamiento de escalas | No se escala: el modelo basado en árboles no lo requiere. |
| 13 | MSE, RMSE y MAPE | Valores reales disponibles en las métricas. |
| 14 | PSI y Gini | Valores reales disponibles; investigar el cambio de distribución señalado por el PSI. |
| 15 | K2 Score | Calculado sobre residuos de prueba; K2 = 8,6487 y p-value = 0,0132. |
| 16 | Gráfica con banda de variabilidad | Revisada; incluye ventas reales, predicción y banda no calibrada. |
| 17 | Tests y evidencias para el vídeo | 12 tests aprobados, cobertura del 87,20 % y evidencias disponibles. |
