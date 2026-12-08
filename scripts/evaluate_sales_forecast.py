"""Evaluate the HealthCore revenue forecast with expanding temporal folds."""

from scripts.sales_forecast import FEATURES, features, fit_model, forecast, load_sales, month_number, split_sales
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import mean_absolute_error, mean_squared_error
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")


def temporal_folds(training_index, splits=5, validation_months=12):
    index = pd.DatetimeIndex(training_index)
    if not index.equals(pd.date_range(index.min(), periods=len(index), freq="MS")):
        raise ValueError(
            "Training months must be unique, consecutive, and ordered")
    splitter = TimeSeriesSplit(n_splits=splits, test_size=validation_months)
    folds = []
    for training, validation in splitter.split(np.arange(len(index))):
        if training[-1] >= validation[0] or validation[0] != training[-1] + 1:
            raise ValueError(
                "Fold training must precede validation without a gap")
        folds.append((training, validation))
    return folds


def evaluate_fold(training, validation):
    trend, forest = fit_model(training)
    log_training = np.log(training)
    training_features = features(log_training).dropna()
    fitted = np.exp(
        trend.predict(month_number(training_features.index))
        + forest.predict(training_features[FEATURES])
    )
    training_actual = training.loc[training_features.index]
    predicted = forecast(training, validation.index)
    training_rmse = np.sqrt(mean_squared_error(training_actual, fitted))
    validation_rmse = np.sqrt(mean_squared_error(validation, predicted))
    return {
        "training_months": len(training),
        "fitted_training_months": len(training_actual),
        "training_start": training.index.min().strftime("%Y-%m"),
        "training_end": training.index.max().strftime("%Y-%m"),
        "validation_start": validation.index.min().strftime("%Y-%m"),
        "validation_end": validation.index.max().strftime("%Y-%m"),
        "train_mae_usd": float(mean_absolute_error(training_actual, fitted)),
        "train_rmse_usd": float(training_rmse),
        "validation_mae_usd": float(mean_absolute_error(validation, predicted)),
        "validation_rmse_usd": float(validation_rmse),
        "train_rmse_percent": float(100 * training_rmse / training_actual.mean()),
        "validation_rmse_percent": float(100 * validation_rmse / validation.mean()),
        "validation_bias_usd": float((predicted - validation).mean()),
    }


def evaluate_training(training):
    if not training.index.equals(pd.date_range("2016-01-01", "2023-12-01", freq="MS")):
        raise ValueError(
            "Cross-validation requires exactly the 2016-2023 training period")
    return [evaluate_fold(training.iloc[train], training.iloc[validation])
            for train, validation in temporal_folds(training.index)]


def diagnose(folds):
    train = np.mean([fold["train_rmse_percent"] for fold in folds])
    validation = np.mean([fold["validation_rmse_percent"] for fold in folds])
    if train > 3 and validation > 3:
        return "underfitting", "Investigate seasonal feature quality and trend residuals before increasing model complexity; compare against the seasonal-naive baseline in fresh rolling-origin backtests."
    if validation > train + 2 and validation > 1.5 * train:
        return "overfitting", "Test stronger forest regularization, starting with a larger min_samples_leaf, using only training-period rolling-origin folds; leave the final holdout untouched."
    return "reasonably well fitted", "Retain the current model as a baseline; repeat rolling-origin evaluation with current authorized monthly revenue before considering staging."


def write_results(folds, output_dir):
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "evaluation_metrics.json").write_text(json.dumps(folds,
                                                                   indent=2, allow_nan=False) + "\n")
    figure, axis = plt.subplots(figsize=(9, 5))
    sizes = [fold["training_months"] for fold in folds]
    axis.plot(sizes, [fold["train_rmse_usd"]
              for fold in folds], marker="o", label="Training RMSE")
    axis.plot(sizes, [fold["validation_rmse_usd"]
              for fold in folds], marker="o", label="Recursive validation RMSE")
    axis.set(title="HealthCore expanding-window learning curve",
             xlabel="Training months", ylabel="RMSE (USD)")
    axis.legend()
    figure.tight_layout()
    figure.savefig(output_dir / "learning_curve.png", dpi=140)
    plt.close(figure)

    diagnosis, action = diagnose(folds)
    summary = []
    for metric in ("train_mae_usd", "train_rmse_usd", "validation_mae_usd", "validation_rmse_usd"):
        values = [fold[metric] for fold in folds]
        summary.append(
            f"- {metric}: ${np.mean(values):,.2f} +/- ${np.std(values, ddof=0):,.2f}")
    rows = ["| Train period | Validation period | Train MAE | Train RMSE | Validation MAE | Validation RMSE | Bias (forecast - actual) |",
            "|---|---|---:|---:|---:|---:|---:|"]
    for fold in folds:
        rows.append(f"| {fold['training_start']} to {fold['training_end']} | {fold['validation_start']} to {fold['validation_end']} | ${fold['train_mae_usd']:,.0f} | ${fold['train_rmse_usd']:,.0f} | ${fold['validation_mae_usd']:,.0f} | ${fold['validation_rmse_usd']:,.0f} | ${fold['validation_bias_usd']:,.0f} |")
    train_percent = np.mean([fold["train_rmse_percent"] for fold in folds])
    validation_percent = np.mean(
        [fold["validation_rmse_percent"] for fold in folds])
    report = "\n".join([
        "# HealthCore Revenue Forecast Evaluation", "",
        "## Scope", "",
        "Five expanding folds use only 2016-2023 consolidated monthly revenue, with 12 validation months each. The 2024-2025 holdout is not used for fitting, scoring, or model selection. Each forest and trend are fitted separately within its training window. Validation is recursively forecast from that window: no observed validation target supplies a lag or rolling feature. Training errors are in-sample, on the fitted rows after the 12-month lag warm-up.", "",
        "## Results", "", *summary, "", *rows, "",
        f"Mean normalized training RMSE: {train_percent:.2f}%; mean normalized validation RMSE: {validation_percent:.2f}%.", "",
        "MAE is the primary Finance-facing metric because it is an average absolute monthly error in USD. RMSE also penalizes larger misses and is reported alongside it. The briefing does not specify whether overestimation or underestimation costs more; signed bias is reported without assuming symmetric business costs.", "",
        "The learning curve compares expanding windows with different validation years, so changes reflect both training size and time-period shifts; it cannot isolate the effect of sample size. Fold standard deviations are descriptive, not confidence intervals, because the expanding training windows overlap.", "",
        "## Diagnosis", "", f"**{diagnosis.capitalize()} (provisional).** {action}", "",
        "This screening rule is an engineering heuristic, not a Finance-approved threshold: if both mean normalized training and validation RMSE exceed 3%, classify underfitting; otherwise classify overfitting if validation exceeds training by more than two percentage points and 50%; otherwise classify reasonably well fitted. Examine per-fold gaps and trend shifts before relying on this label. A single time series and five overlapping folds cannot conclusively distinguish structural change from model variance.", "",
        "## Operational limits", "", "Finance's acceptable error and asymmetric cost are not specified. The dataset ends in 2025, so current decisions require authorized newer data and renewed rolling-origin validation. Regional visit-mix PSI cannot be measured from consolidated-only observations. Human review, access controls, auditability, retention and jurisdiction safeguards remain required before staging or operational use.", "",
    ])
    (output_dir / "evaluation_report.md").write_text(report)
    return diagnosis


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path,
                        default=Path("data/raw/healthcore_sales.csv"))
    parser.add_argument("--output", type=Path, default=Path("data/eval"))
    args = parser.parse_args()
    training, _ = split_sales(load_sales(args.input))
    folds = evaluate_training(training["revenue_usd"])
    print(f"Provisional diagnosis: {write_results(folds, args.output)}")


if __name__ == "__main__":
    main()
