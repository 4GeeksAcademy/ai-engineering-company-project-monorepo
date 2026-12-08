"""Evaluación temporal recursiva del modelo de ventas de Brasaland."""

import argparse
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.model_selection import TimeSeriesSplit

from scripts.sales_forecast import ROOT, load_sales, recursive_forecast, split_sales, training_features


HORIZON = 24
FOLDS = 5


def temporal_splits(train: pd.DataFrame):
    """Five expanding origins with 24-month validation windows, spaced 12 months apart."""
    if len(train) != 96 or not train.index.equals(
        pd.date_range("2016-01-01", "2023-12-01", freq="MS")
    ):
        raise ValueError("Se requieren los 96 meses de entrenamiento en orden cronológico")
    splitter = TimeSeriesSplit(n_splits=FOLDS, test_size=12)
    for fitting, first_year in splitter.split(train.iloc[:-12]):
        start = first_year[0]
        validation = np.arange(start, start + HORIZON)
        if fitting[-1] + 1 != start or validation[-1] >= len(train):
            raise ValueError("Fold temporal inválido")
        yield fitting, validation


def fold_evaluation(train: pd.DataFrame, fitting, validation, estimator):
    fit_data = train.iloc[fitting]
    valid_data = train.iloc[validation]
    x_fit, y_fit = training_features(fit_data)
    model = clone(estimator)
    model.fit(x_fit, y_fit)
    fitted = model.predict(x_fit)
    prediction = recursive_forecast(model, fit_data, valid_data.index)["prediction"]
    actual = valid_data["revenue_usd"].to_numpy()
    result = {
        "train_months": len(fit_data),
        "fit_rows": len(x_fit),
        "train_start": fit_data.index[0].strftime("%Y-%m"),
        "train_end": fit_data.index[-1].strftime("%Y-%m"),
        "validation_start": valid_data.index[0].strftime("%Y-%m"),
        "validation_end": valid_data.index[-1].strftime("%Y-%m"),
        "train_mae": float(mean_absolute_error(y_fit, fitted)),
        "train_rmse": float(np.sqrt(mean_squared_error(y_fit, fitted))),
        "validation_mae": float(mean_absolute_error(actual, prediction)),
        "validation_rmse": float(np.sqrt(mean_squared_error(actual, prediction))),
    }
    return result, prediction


def evaluate_folds(train: pd.DataFrame, estimator) -> pd.DataFrame:
    return pd.DataFrame([
        fold_evaluation(train, fitting, validation, estimator)[0]
        for fitting, validation in temporal_splits(train)
    ])


def save_results(folds: pd.DataFrame, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    folds.to_csv(output / "fold_metrics.csv", index=False)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    for ax, metric in zip(axes, ("mae", "rmse")):
        ax.plot(folds["fit_rows"], folds[f"train_{metric}"], marker="o", label="Entrenamiento")
        ax.plot(folds["fit_rows"], folds[f"validation_{metric}"], marker="o", label="Validación recursiva")
        ax.set(xlabel="Filas de entrenamiento", ylabel=f"{metric.upper()} (USD)")
        ax.legend()
    fig.tight_layout()
    fig.savefig(output / "learning_curve.png", dpi=150)
    plt.close(fig)

    summaries = []
    for column in ("train_mae", "validation_mae", "train_rmse", "validation_rmse"):
        summaries.append(f"| {column} | {folds[column].mean():.2f} | {folds[column].std(ddof=0):.2f} |")
    fold_lines = []
    for i, row in enumerate(folds.itertuples(index=False), 1):
        fold_lines.append(
            f"| {i} | {row.train_start}–{row.train_end} | {row.validation_start}–{row.validation_end} | "
            f"{row.fit_rows} | {row.train_mae:.2f} | {row.validation_mae:.2f} | "
            f"{row.train_rmse:.2f} | {row.validation_rmse:.2f} |"
        )
    report = "\n".join([
        "# Evaluación temporal del modelo de ventas de Brasaland",
        "",
        "Cinco folds expansivos sobre 2016–2023. Cada validación pronostica 24 meses "
        "recursivamente desde su origen, sin incorporar ventas observadas de la ventana.",
        "Los orígenes están separados 12 meses y las ventanas de validación se solapan; "
        "la desviación estándar descriptiva (ddof=0) no supone independencia entre folds. "
        "2024–2025 permanece reservado y no se usa en la evaluación ni en el ajuste.",
        "El error de entrenamiento es in-sample, con lags históricos observados; "
        "el error de validación es recursivo, por lo que la brecha también refleja el horizonte.",
        "",
        "## Resultados por fold (USD)",
        "",
        "| Fold | Entrenamiento | Validación | Filas | MAE train | MAE val | RMSE train | RMSE val |",
        "|---|---|---|---:|---:|---:|---:|---:|",
        *fold_lines,
        "",
        "## Media y desviación estándar entre folds (USD)",
        "",
        "| Métrica | Media | Desviación estándar |",
        "|---|---:|---:|",
        *summaries,
        "",
        "## Interpretación",
        "",
        "MAE expresa el error mensual típico en USD; RMSE penaliza más los errores grandes "
        "que pueden afectar compras y planificación de las 14 ubicaciones. Se prioriza RMSE "
        "como indicador preventivo, sin afirmar una función de costes que el briefing no define.",
        "La [curva de aprendizaje](learning_curve.png) y la tabla deben revisarse junto con "
        "la variabilidad temporal antes de decidir si existe sobreajuste, subajuste o buen ajuste.",
        "",
        "**Diagnóstico y acción correctiva:** pendientes de revisión del equipo; no se ha "
        "definido un umbral de error aceptable ni una regla que permita clasificar automáticamente "
        "estos resultados. Evaluar primero la brecha y los errores por horizonte y mes, "
        "usando exclusivamente validación temporal antes de escoger cualquier cambio.",
        "",
    ])
    (output / "evaluation_report.md").write_text(report, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/raw/brasaland_sales.csv")
    parser.add_argument("--model", type=Path, default=ROOT / "reports/sales_forecast/modelo.joblib")
    parser.add_argument("--output", type=Path, default=ROOT / "data/eval")
    args = parser.parse_args()
    train, _ = split_sales(load_sales(args.data))
    estimator = joblib.load(args.model)
    folds = evaluate_folds(train, estimator)
    save_results(folds, args.output)
    print(folds.to_string(index=False))


if __name__ == "__main__":
    main()
