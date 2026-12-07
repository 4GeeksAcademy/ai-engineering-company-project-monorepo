# Evaluación temporal del modelo de ventas

## Alcance

La [evaluación oficial](https://raw.githubusercontent.com/4GeeksAcademy/ai-engineering-syllabus/main/content/projects/ai-eng-evaluating-regression-model/README.es.md) exige validación temporal, curva de aprendizaje y diagnóstico. El [briefing de Brasaland](https://raw.githubusercontent.com/4GeeksAcademy/ai-engineering-syllabus/main/content/contexts/sales-forecasting/brasaland/brasaland-BRIEFING.es.md) relaciona el pronóstico con las compras, los precios y la planificación de 14 locales, pero no cuantifica un coste asimétrico de sobreestimar o subestimar.

`scripts/regression_model_eval.py` carga el modelo anterior y clona sus hiperparámetros sin reutilizar su ajuste. Para cada fold vuelve a entrenar con las features existentes. Solo evalúa meses de 2016–2023; 2024–2025 queda reservado. Usa `TimeSeriesSplit` para generar cinco orígenes expansivos, separados 12 meses, y evalúa a continuación 24 meses recursivamente, con predicciones en lugar de ventas reales futuras para los lags y medias. Los folds de validación se solapan: la desviación estándar descriptiva no implica independencia.

La curva utiliza los tamaños crecientes de estos folds, no un periodo de validación fijo. El error de entrenamiento es in-sample con historial observado; el de validación corresponde a 24 pasos recursivos. Su diferencia también refleja el horizonte y el cambio temporal de la distribución; no basta por sí sola para atribuir sobreajuste. Se prioriza RMSE por su mayor sensibilidad a errores grandes que afectan la planificación, y se reporta también MAE para interpretar el error típico en USD.

## Ejecución prevista

Con acceso autorizado a los datos y al directorio de salida:

```bash
uv sync
uv run python -m scripts.regression_model_eval
uv run python -m pytest -o addopts= tests/pipelines/test_regression_model_eval.py tests/pipelines/test_sales_forecast.py -q
```

El script está preparado para generar `data/eval/learning_curve.png`, `data/eval/fold_metrics.csv` y `data/eval/evaluation_report.md`. El informe generado requiere un diagnóstico y una acción correctiva revisados por el equipo: no se ha definido un umbral de error aceptable que permita clasificar automáticamente el ajuste. Los archivos y las métricas reales no se han generado en esta sesión porque las carpetas `data/raw/` y `data/eval/` están restringidas por la política de contenido de la organización.

## Verificación y pendientes

- En Python 3.12, **16 pruebas aprobadas en 6,35 s** para evaluación y pronóstico, con datos sintéticos. Se verifican orden, horizonte, independencia de los valores reales de validación y generación de salidas sintéticas.
- `uv lock --check` terminó correctamente; se reutilizan las dependencias existentes. Pylance no encontró errores sintácticos en los archivos nuevos.
- El comando de pruebas explícito evita la configuración predeterminada de cobertura, que apunta a otro proyecto. No se encontró configuración CI en `.github/`; la ejecución real en CI sigue pendiente.
- Pendientes: evaluación con datos oficiales, métricas reales por fold, gráfica e informe en las rutas solicitadas, clasificación del ajuste y acción correctiva basada en esos resultados.
