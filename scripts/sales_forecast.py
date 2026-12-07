"""Entrenamiento reproducible del pronóstico mensual consolidado de Brasaland."""

import argparse
import json
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import normaltest
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error
from statsmodels.tsa.seasonal import seasonal_decompose


ROOT = Path(__file__).resolve().parents[1]
FEATURES = ["lag_1", "lag_3", "lag_12", "mean_3", "mean_12", "month_sin", "month_cos"]
REQUIRED = {"month", "revenue_usd", "covers_served", "avg_ticket_usd", "market"}


def load_sales(path: Path) -> pd.DataFrame:
    data = pd.read_csv(path)
    missing = REQUIRED - set(data.columns)
    if missing:
        raise ValueError(f"Faltan columnas: {sorted(missing)}")
    if data[list(REQUIRED)].isna().any().any():
        raise ValueError("Hay valores nulos en columnas obligatorias")
    if data["market"].astype(str).str.strip().eq("").any():
        raise ValueError("Hay mercados vacíos")
    data["month"] = pd.to_datetime(data["month"], format="%Y-%m-%d", errors="raise")
    if (data["month"].dt.day != 1).any():
        raise ValueError("Las fechas deben corresponder al primer día del mes")
    for column in ("revenue_usd", "covers_served", "avg_ticket_usd"):
        data[column] = pd.to_numeric(data[column], errors="raise")
        if not np.isfinite(data[column]).all():
            raise ValueError(f"{column} contiene valores no finitos")
    if (data["revenue_usd"] <= 0).any():
        raise ValueError("Las ventas deben ser positivas")
    consolidated = data.loc[data["market"] == "consolidated"].sort_values("month").copy()
    expected = pd.date_range("2016-01-01", "2025-12-01", freq="MS")
    if not pd.DatetimeIndex(consolidated["month"]).equals(expected):
        raise ValueError("Se requieren exactamente los 120 meses consolidados de 2016 a 2025")
    return consolidated.set_index("month")


def split_sales(data: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    train = data.loc["2016-01-01":"2023-12-01"].copy()
    test = data.loc["2024-01-01":"2025-12-01"].copy()
    if len(train) != 96 or len(test) != 24 or train.index.max() >= test.index.min():
        raise ValueError("El split debe contener 96 meses de entrenamiento y 24 de prueba")
    return train, test


def make_features(history: pd.Series, month: pd.Timestamp) -> dict[str, float]:
    if len(history) < 12:
        raise ValueError("Se necesitan al menos 12 meses de historial")
    angle = 2 * np.pi * (month.month - 1) / 12
    return {
        "lag_1": float(history.iloc[-1]),
        "lag_3": float(history.iloc[-3]),
        "lag_12": float(history.iloc[-12]),
        "mean_3": float(history.iloc[-3:].mean()),
        "mean_12": float(history.iloc[-12:].mean()),
        "month_sin": float(np.sin(angle)),
        "month_cos": float(np.cos(angle)),
    }


def training_features(train: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    sales = train["revenue_usd"]
    rows = [make_features(sales.iloc[:i], sales.index[i]) for i in range(12, len(sales))]
    return pd.DataFrame(rows, index=sales.index[12:], columns=FEATURES), sales.iloc[12:]


def recursive_forecast(
    model: RandomForestRegressor, train: pd.DataFrame, months: pd.DatetimeIndex
) -> pd.DataFrame:
    history = train["revenue_usd"].copy()
    rows = []
    for month in months:
        features = pd.DataFrame([make_features(history, month)], columns=FEATURES)
        prediction = float(model.predict(features)[0])
        tree_predictions = np.array([tree.predict(features.to_numpy())[0] for tree in model.estimators_])
        lower, upper = np.quantile(tree_predictions, [0.05, 0.95])
        rows.append((prediction, float(lower), float(upper)))
        history.loc[month] = prediction
    return pd.DataFrame(rows, index=months, columns=["prediction", "lower", "upper"])


def population_stability_index(reference: np.ndarray, current: np.ndarray) -> float:
    edges = np.unique(np.quantile(reference, np.linspace(0, 1, 11)))
    if len(edges) < 2:
        raise ValueError("PSI requiere variación en la referencia")
    edges[0], edges[-1] = -np.inf, np.inf
    ref = np.histogram(reference, bins=edges)[0] / len(reference)
    cur = np.histogram(current, bins=edges)[0] / len(current)
    ref = np.maximum(ref, 1e-6)
    cur = np.maximum(cur, 1e-6)
    ref, cur = ref / ref.sum(), cur / cur.sum()
    return float(np.sum((cur - ref) * np.log(cur / ref)))


def normalized_gini(actual: np.ndarray, prediction: np.ndarray) -> float:
    actual = np.asarray(actual, dtype=float)
    prediction = np.asarray(prediction, dtype=float)
    differences = actual[:, None] - actual[None, :]
    denominator = np.abs(differences).sum()
    if denominator == 0:
        raise ValueError("Gini normalizado requiere ventas reales no constantes")
    return float((differences * np.sign(prediction[:, None] - prediction[None, :])).sum() / denominator)


def evaluate(train: pd.DataFrame, test: pd.DataFrame, forecast: pd.DataFrame) -> dict:
    actual = test["revenue_usd"].to_numpy()
    predicted = forecast["prediction"].to_numpy()
    mse = float(mean_squared_error(actual, predicted))
    residuals = actual - predicted
    if len(residuals) < 8 or not np.isfinite(residuals).all() or np.ptp(residuals) == 0:
        raise ValueError("K2 requiere al menos 8 residuos finitos y no constantes")
    k2 = normaltest(residuals)
    if not np.isfinite(k2.statistic) or not np.isfinite(k2.pvalue):
        raise ValueError("No se pudo calcular K2 para los residuos")
    return {
        "mse_usd2": mse,
        "rmse_usd": float(np.sqrt(mse)),
        "mape_percent": float(np.mean(np.abs((actual - predicted) / actual)) * 100),
        "psi_train_vs_test_revenue": population_stability_index(train["revenue_usd"].to_numpy(), actual),
        "normalized_gini": normalized_gini(actual, predicted),
        "k2_score": float(k2.statistic),
        "k2_pvalue": float(k2.pvalue),
    }


def run(data_path: Path, output: Path) -> dict:
    data = load_sales(data_path)
    train, test = split_sales(data)
    features, target = training_features(train)
    model = RandomForestRegressor(n_estimators=300, random_state=42, n_jobs=-1)
    model.fit(features, target)
    forecast = recursive_forecast(model, train, test.index)
    metrics = evaluate(train, test, forecast)
    output.mkdir(parents=True, exist_ok=True)
    forecast["actual"] = test["revenue_usd"]
    forecast.to_csv(output / "predicciones.csv", index_label="month")
    (output / "metricas.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    joblib.dump(model, output / "modelo.joblib")

    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(forecast.index, forecast["actual"], label="Ventas reales")
    ax.plot(forecast.index, forecast["prediction"], label="Predicción recursiva")
    ax.fill_between(forecast.index, forecast["lower"], forecast["upper"], alpha=0.25, label="Percentiles 5–95 de árboles")
    ax.set(title="Brasaland: ventas mensuales 2024–2025", ylabel="USD")
    ax.legend()
    fig.tight_layout()
    fig.savefig(output / "predicciones.png", dpi=150)
    plt.close(fig)

    decomposition = seasonal_decompose(train["revenue_usd"], model="additive", period=12)
    fig = decomposition.plot()
    fig.set_size_inches(12, 8)
    fig.tight_layout()
    fig.savefig(output / "descomposicion_entrenamiento.png", dpi=150)
    plt.close(fig)
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/raw/brasaland_sales.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "docs/evidence/sales-forecast")
    args = parser.parse_args()
    print(json.dumps(run(args.data, args.output), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
