# Evaluación temporal del modelo de ventas de Brasaland

Cinco folds expansivos sobre 2016–2023. Cada validación pronostica 24 meses recursivamente desde su origen, sin incorporar ventas observadas de la ventana.
Los orígenes están separados 12 meses y las ventanas de validación se solapan; la desviación estándar descriptiva (ddof=0) no supone independencia entre folds. 2024–2025 permanece reservado y no se usa en la evaluación ni en el ajuste.
El error de entrenamiento es in-sample, con lags históricos observados; el error de validación es recursivo, por lo que la brecha también refleja el horizonte.

## Resultados por fold (USD)

| Fold | Entrenamiento   | Validación      | Filas | MAE train |  MAE val | RMSE train | RMSE val |
| ---- | --------------- | --------------- | ----: | --------: | -------: | ---------: | -------: |
| 1    | 2016-01–2017-12 | 2018-01–2019-12 |    12 |  13251.11 | 37440.13 |   18819.86 | 48477.03 |
| 2    | 2016-01–2018-12 | 2019-01–2020-12 |    24 |   7843.38 | 40533.54 |   10440.40 | 47957.42 |
| 3    | 2016-01–2019-12 | 2020-01–2021-12 |    36 |   8480.23 | 45709.89 |   10238.85 | 53286.84 |
| 4    | 2016-01–2020-12 | 2021-01–2022-12 |    48 |   8415.66 | 45439.55 |   10261.27 | 51396.94 |
| 5    | 2016-01–2021-12 | 2022-01–2023-12 |    60 |   8991.39 | 42391.46 |   10507.41 | 51323.38 |

## Media y desviación estándar entre folds (USD)

| Métrica         |    Media | Desviación estándar |
| --------------- | -------: | ------------------: |
| train_mae       |  9396.35 |             1961.43 |
| validation_mae  | 42302.91 |             3105.84 |
| train_rmse      | 12053.56 |             3384.71 |
| validation_rmse | 50488.32 |             1990.24 |

## Interpretación

MAE expresa el error mensual típico en USD; RMSE penaliza más los errores grandes que pueden afectar compras y planificación de las 14 ubicaciones. Se prioriza RMSE como indicador preventivo, sin afirmar una función de costes que el briefing no define.
La [curva de aprendizaje](learning_curve.png) y la tabla deben revisarse junto con la variabilidad temporal antes de decidir si existe sobreajuste, subajuste o buen ajuste.

**Diagnóstico y acción correctiva:** pendientes de revisión del equipo; no se ha definido un umbral de error aceptable ni una regla que permita clasificar automáticamente estos resultados. Evaluar primero la brecha y los errores por horizonte y mes, usando exclusivamente validación temporal antes de escoger cualquier cambio.

## Diagnóstico técnico

El modelo presenta indicios de overfitting. La curva de aprendizaje muestra una brecha persistente entre los errores de entrenamiento y validación.

En el último fold, el MAE de entrenamiento es de 8.991,39 USD frente a 42.391,46 USD en validación. El RMSE es de 10.507,41 USD en entrenamiento y 51.323,38 USD en validación.

Esta diferencia indica dificultades de generalización. Sin embargo, parte de la brecha puede atribuirse al horizonte predictivo recursivo de 24 meses, por lo que no puede atribuirse exclusivamente al sobreajuste.

## Acción correctiva

Se propone evaluar la regularización del modelo Random Forest mediante los hiperparámetros max_depth, min_samples_leaf y min_samples_split, utilizando exclusivamente validación cruzada temporal.

También se recomienda analizar los errores por horizonte predictivo y comparar entrenamiento y validación bajo condiciones equivalentes para determinar cuánto error se debe a la acumulación de errores en las predicciones recursivas.

El conjunto de prueba de 2024-2025 permanecerá reservado para la evaluación final, sin utilizarse para seleccionar hiperparámetros.

## Justificación de las métricas de negocio

Se selecciona RMSE como métrica principal porque penaliza especialmente los errores de predicción de mayor magnitud, que pueden afectar a la planificación financiera y operativa de las 14 ubicaciones de Brasaland.

Sobreestimar las ventas puede provocar compras excesivas de insumos, desperdicio de productos perecederos y costes innecesarios. Subestimarlas puede provocar falta de inventario y pérdida de oportunidades de venta.

El BRIEFING no cuantifica cuál de estos dos errores resulta más costoso, por lo que no se presupone una asimetría económica sin evidencia.

El MAE se utiliza como métrica complementaria porque permite interpretar fácilmente el error absoluto medio en USD y facilita la comunicación de resultados con la dirección y el equipo de operaciones.

La evaluación tiene en cuenta el crecimiento anual del 3 % al 7 %, la caída estacional de enero y el incremento de ventas de diciembre descritos en el BRIEFING.
