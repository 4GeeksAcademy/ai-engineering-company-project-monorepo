"""Run the HealthCore monthly revenue forecasting experiment."""

from statsmodels.tsa.seasonal import seasonal_decompose
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")


EXPECTED_COLUMNS = [
    "month", "revenue_usd", "visits_count", "avg_revenue_per_visit_usd", "region"
]
EXPECTED_MONTHS = pd.date_range("2016-01-01", "2025-12-01", freq="MS")
FEATURES = ["lag_1", "lag_12", "rolling_mean_3",
            "rolling_std_3", "month_sin", "month_cos"]


def load_sales(path):
    frame = pd.read_csv(path, keep_default_na=True, na_values=["", " "])
    if list(frame.columns) != EXPECTED_COLUMNS:
        raise ValueError(
            f"Expected columns {EXPECTED_COLUMNS}, got {list(frame.columns)}")
    if frame["region"].isna().any() or not frame["region"].eq("consolidated").all():
        raise ValueError(
            "The supplied dataset must contain only consolidated rows")
    frame["month"] = pd.to_datetime(frame["month"], errors="coerce")
    for column in ["revenue_usd", "visits_count", "avg_revenue_per_visit_usd"]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame = frame.sort_values("month").set_index("month")
    if not frame.index.equals(EXPECTED_MONTHS):
        raise ValueError(
            "Expected exactly one row per month from 2016-01 through 2025-12")
    if not np.isfinite(frame["revenue_usd"]).all() or (frame["revenue_usd"] <= 0).any():
        raise ValueError(
            "Monthly revenue must be finite and positive; it cannot be imputed")
    return frame


def split_sales(frame):
    train = frame.loc["2016-01-01":"2023-12-01"].copy()
    test = frame.loc["2024-01-01":"2025-12-01"].copy()
    if not train.index.equals(EXPECTED_MONTHS[:96]) or not test.index.equals(EXPECTED_MONTHS[96:]):
        raise ValueError(
            "Expected 96 training months followed by 24 test months")
    return train, test


def features(series):
    previous = series.shift(1)
    month = series.index.month.to_numpy()
    return pd.DataFrame({
        "lag_1": previous,
        "lag_12": series.shift(12),
        "rolling_mean_3": previous.rolling(3).mean(),
        "rolling_std_3": previous.rolling(3).std(),
        "month_sin": np.sin(2 * np.pi * month / 12),
        "month_cos": np.cos(2 * np.pi * month / 12),
    }, index=series.index)


def month_number(index):
    return ((index.year - 2016) * 12 + index.month - 1).to_numpy().reshape(-1, 1)


def fit_model(series):
    log_series = np.log(series)
    trend = LinearRegression().fit(month_number(series.index), log_series.to_numpy())
    feature_frame = features(log_series).dropna()
    residual = log_series.loc[feature_frame.index] - \
        trend.predict(month_number(feature_frame.index))
    forest = RandomForestRegressor(
        n_estimators=300, min_samples_leaf=2, random_state=42, n_jobs=-1)
    forest.fit(feature_frame[FEATURES], residual)
    return trend, forest


def forecast(series, future_index):
    trend, forest = fit_model(series)
    history = np.log(series).copy()
    predictions = []
    for month in future_index:
        placeholder = pd.Series([np.nan], index=pd.DatetimeIndex([month]))
        row = features(pd.concat([history, placeholder])
                       ).loc[[month], FEATURES]
        estimate = trend.predict(month_number(row.index))[
            0] + forest.predict(row)[0]
        history.loc[month] = estimate
        predictions.append(float(np.exp(estimate)))
    return pd.Series(predictions, index=future_index, name="prediction_usd")


def population_stability(reference, actual):
    edges = np.unique(np.quantile(reference, np.linspace(0, 1, 11)))
    if len(edges) < 3:
        return None
    edges[0], edges[-1] = -np.inf, np.inf
    reference_counts = np.histogram(reference, bins=edges)[0].astype(float)
    actual_counts = np.histogram(actual, bins=edges)[0].astype(float)
    reference_fraction = (reference_counts + 0.5) / \
        (len(reference) + 0.5 * len(reference_counts))
    actual_fraction = (actual_counts + 0.5) / \
        (len(actual) + 0.5 * len(actual_counts))
    return float(np.sum((actual_fraction - reference_fraction) * np.log(actual_fraction / reference_fraction)))


def normalized_gini(actual, prediction):
    actual = np.asarray(actual, dtype=float)
    prediction = np.asarray(prediction, dtype=float)

    def concentration(score):
        order = np.argsort(-score, kind="stable")
        cumulative = np.cumsum(actual[order]) / actual.sum()
        return np.sum(cumulative - np.arange(1, len(actual) + 1) / len(actual))
    perfect = concentration(actual)
    return float(concentration(prediction) / perfect) if perfect else None


def run(input_path, output_dir, future_months=24):
    if future_months < 1:
        raise ValueError("Future forecast horizon must be at least one month")
    frame = load_sales(input_path)
    train, test = split_sales(frame)
    series = train["revenue_usd"]
    decomposition = seasonal_decompose(
        series, model="multiplicative", period=12)
    output_dir.mkdir(parents=True, exist_ok=True)
    figure = decomposition.plot()
    figure.set_size_inches(10, 8)
    figure.tight_layout()
    figure.savefig(output_dir / "training_decomposition.png", dpi=140)
    plt.close(figure)

    calibration_train = series.iloc[:72]
    calibration_actual = series.iloc[72:]
    calibration_prediction = forecast(
        calibration_train, calibration_actual.index)
    relative_errors = np.abs(calibration_actual -
                             calibration_prediction) / calibration_prediction
    width = float(np.quantile(relative_errors, 0.90, method="higher"))
    predicted = forecast(series, test.index)
    actual = test["revenue_usd"]
    seasonal_baseline = pd.Series(
        np.tile(series.iloc[-12:].to_numpy(), 2), index=test.index)
    lower = predicted * max(0, 1 - width)
    upper = predicted * (1 + width)
    seasonal_factors = decomposition.seasonal.groupby(
        decomposition.seasonal.index.month).mean()
    metrics = {
        "train_months": len(train), "test_months": len(test),
        "mse_usd_squared": float(mean_squared_error(actual, predicted)),
        "rmse_usd": float(np.sqrt(mean_squared_error(actual, predicted))),
        "rmse_percent_of_mean_revenue": float(100 * np.sqrt(mean_squared_error(actual, predicted)) / actual.mean()),
        "mae_usd": float(mean_absolute_error(actual, predicted)),
        "wape_percent": float(100 * np.abs(actual - predicted).sum() / actual.sum()),
        "seasonal_naive_mae_usd": float(mean_absolute_error(actual, seasonal_baseline)),
        "seasonal_naive_wape_percent": float(100 * np.abs(actual - seasonal_baseline).sum() / actual.sum()),
        "revenue_psi_train_vs_test": population_stability(series, actual),
        "normalized_revenue_gini": normalized_gini(actual, predicted),
        "r2_score": float(r2_score(actual, predicted)),
        "regional_visit_mix_psi": None,
        "regional_visit_mix_note": "Not available: the dataset contains only consolidated rows.",
        "calibration_relative_error_90th_percentile": width,
        "test_interval_coverage": float(((actual >= lower) & (actual <= upper)).mean()),
        "seasonal_factor_oct_dec_mean": float(seasonal_factors.loc[[10, 11, 12]].mean()),
        "seasonal_factor_jul_aug_mean": float(seasonal_factors.loc[[7, 8]].mean()),
    }
    (output_dir / "metrics.json").write_text(json.dumps(metrics,
                                                        indent=2, allow_nan=False) + "\n")
    pd.DataFrame({"actual_usd": actual, "prediction_usd": predicted, "lower_usd": lower,
                 "upper_usd": upper}).to_csv(output_dir / "test_forecast.csv", index_label="month")
    figure, axis = plt.subplots(figsize=(11, 5))
    axis.plot(actual.index, actual, label="Actual", color="#1d3557")
    axis.plot(predicted.index, predicted, label="Forecast", color="#b33b28")
    axis.fill_between(predicted.index, lower.to_numpy(), upper.to_numpy(
    ), color="#e4a95c", alpha=0.35, label="Training calibration range")
    axis.set(title="HealthCore monthly revenue: 24-month holdout",
             ylabel="Revenue (USD)", xlabel="Month")
    axis.legend()
    figure.tight_layout()
    figure.savefig(output_dir / "test_forecast.png", dpi=140)
    plt.close(figure)

    future_index = pd.date_range(
        frame.index.max() + pd.offsets.MonthBegin(), periods=future_months, freq="MS")
    future_prediction = forecast(frame["revenue_usd"], future_index)
    future_width = float(np.quantile(
        np.abs(actual - predicted) / predicted, 0.90, method="higher"))
    future_lower = future_prediction * max(0, 1 - future_width)
    future_upper = future_prediction * (1 + future_width)
    pd.DataFrame({"prediction_usd": future_prediction, "lower_usd": future_lower,
                 "upper_usd": future_upper}).to_csv(output_dir / "future_forecast.csv", index_label="month")
    figure, axis = plt.subplots(figsize=(11, 5))
    axis.plot(future_prediction.index, future_prediction,
              label="Forecast", color="#b33b28")
    axis.fill_between(future_prediction.index, future_lower.to_numpy(
    ), future_upper.to_numpy(), color="#e4a95c", alpha=0.35, label="Holdout-calibrated range")
    axis.set(title="HealthCore revenue forecast after December 2025",
             ylabel="Revenue (USD)", xlabel="Month")
    axis.legend()
    figure.tight_layout()
    figure.savefig(output_dir / "future_forecast.png", dpi=140)
    plt.close(figure)
    print(json.dumps(metrics, indent=2, allow_nan=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path,
                        default=Path("data/raw/healthcore_sales.csv"))
    parser.add_argument("--output", type=Path,
                        default=Path("artifacts/sales-forecast"))
    parser.add_argument("--future-months", type=int, default=24)
    args = parser.parse_args()
    run(args.input, args.output, args.future_months)


if __name__ == "__main__":
    main()
