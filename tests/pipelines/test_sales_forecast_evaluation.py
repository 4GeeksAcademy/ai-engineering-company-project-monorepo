import numpy as np
import pandas as pd
import pytest

from scripts import evaluate_sales_forecast
from scripts.evaluate_sales_forecast import diagnose, evaluate_fold, temporal_folds, write_results


def test_folds_are_expanding_chronological_and_exclude_holdout():
    index = pd.date_range("2016-01-01", "2023-12-01", freq="MS")
    folds = temporal_folds(index)
    assert len(folds) == 5
    previous_training = np.array([], dtype=int)
    previous_validation = np.array([], dtype=int)
    for training, validation in folds:
        assert np.array_equal(training, np.arange(len(training)))
        assert np.array_equal(validation, np.arange(
            training[-1] + 1, training[-1] + 13))
        assert set(previous_training).issubset(training)
        if len(previous_validation):
            assert previous_validation[-1] < validation[0]
        assert index[training[-1]] < index[validation[0]
                                           ] <= index[validation[-1]]
        assert index[validation[-1]] <= pd.Timestamp("2023-12-01")
        previous_training, previous_validation = training, validation


def test_folds_reject_shuffled_or_missing_months():
    index = pd.date_range("2016-01-01", periods=96, freq="MS")
    with pytest.raises(ValueError, match="ordered"):
        temporal_folds(index[::-1])
    with pytest.raises(ValueError, match="consecutive"):
        temporal_folds(index.delete(10))


def test_fold_forecast_does_not_use_validation_targets(monkeypatch):
    index = pd.date_range("2016-01-01", periods=48, freq="MS")
    revenue = pd.Series(np.arange(1, 49, dtype=float) + 100, index=index)
    training = revenue.iloc[:36]
    validation = revenue.iloc[36:]
    forecasts = []
    original_forecast = evaluate_sales_forecast.forecast

    def record_forecast(history, future_index):
        result = original_forecast(history, future_index)
        forecasts.append(result)
        return result

    monkeypatch.setattr(evaluate_sales_forecast, "forecast", record_forecast)
    original_metrics = evaluate_fold(training, validation)
    changed_metrics = evaluate_fold(training, validation * 2)

    pd.testing.assert_series_equal(forecasts[0], forecasts[1])
    assert original_metrics["validation_mae_usd"] != changed_metrics["validation_mae_usd"]
    assert original_metrics["training_end"] < original_metrics["validation_start"]


@pytest.mark.parametrize(
    ("train", "validation", "expected"),
    [(4.0, 5.0, "underfitting"), (1.0, 4.0, "overfitting"),
     (1.0, 2.0, "reasonably well fitted")],
)
def test_diagnosis_is_explicit_and_provisional(train, validation, expected):
    folds = [{"train_rmse_percent": train,
              "validation_rmse_percent": validation}]
    assert diagnose(folds)[0] == expected


def test_report_and_learning_curve_are_written(tmp_path):
    fold = {
        "training_months": 36, "fitted_training_months": 24,
        "training_start": "2016-01", "training_end": "2018-12",
        "validation_start": "2019-01", "validation_end": "2019-12",
        "train_mae_usd": 1.0, "train_rmse_usd": 2.0,
        "validation_mae_usd": 3.0, "validation_rmse_usd": 4.0,
        "train_rmse_percent": 1.0, "validation_rmse_percent": 2.0,
        "validation_bias_usd": -1.0,
    }
    assert write_results([fold] * 5, tmp_path) == "reasonably well fitted"
    assert (tmp_path / "learning_curve.png").stat().st_size > 0
    assert (tmp_path / "evaluation_metrics.json").is_file()
    report = (tmp_path / "evaluation_report.md").read_text()
    assert "2016-2023" in report
    assert "Reasonably well fitted (provisional)" in report
    assert "overestimation or underestimation" in report
