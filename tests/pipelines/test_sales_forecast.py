import json

import numpy as np
import pandas as pd
import pytest

from scripts import sales_forecast
from scripts.sales_forecast import features, forecast, split_sales


def sample_frame():
    months = pd.date_range("2016-01-01", "2025-12-01", freq="MS")
    return pd.DataFrame({"revenue_usd": np.arange(1, 121, dtype=float)}, index=months)


def test_split_uses_first_eight_years_and_last_two_years():
    frame = sample_frame()
    train, test = split_sales(frame)

    assert len(train) == 96
    assert len(test) == 24
    assert train.index.min() == pd.Timestamp("2016-01-01")
    assert train.index.max() == pd.Timestamp("2023-12-01")
    assert test.index.min() == pd.Timestamp("2024-01-01")
    assert test.index.max() == pd.Timestamp("2025-12-01")
    assert train.index.intersection(test.index).empty
    with pytest.raises(ValueError):
        split_sales(frame.iloc[:-1])


def test_lag_and_rolling_features_only_use_prior_months():
    series = sample_frame()["revenue_usd"]
    row = features(series).iloc[12]
    assert row["lag_1"] == series.iloc[11]
    assert row["lag_12"] == series.iloc[0]
    assert row["rolling_mean_3"] == series.iloc[9:12].mean()
    assert row["rolling_std_3"] == series.iloc[9:12].std()

    altered = series.copy()
    altered.iloc[12:] = 99999
    pd.testing.assert_series_equal(
        features(series).iloc[12], features(altered).iloc[12])


def test_forecast_does_not_use_holdout_revenue():
    frame = sample_frame()
    train, test = split_sales(frame)
    baseline = forecast(train["revenue_usd"], test.index)
    frame.loc[test.index, "revenue_usd"] *= 100
    changed_train, changed_test = split_sales(frame)
    changed = forecast(changed_train["revenue_usd"], changed_test.index)
    pd.testing.assert_series_equal(baseline, changed)


def test_reported_r2_uses_holdout_actuals_and_predictions(monkeypatch, tmp_path):
    forecast_calls = []

    def fake_forecast(series, index):
        forecast_calls.append((series.index.copy(), index.copy()))
        return pd.Series(sales_forecast.month_number(index).ravel() + 2, index=index)

    monkeypatch.setattr(sales_forecast, "load_sales",
                        lambda path: sample_frame())
    monkeypatch.setattr(sales_forecast, "forecast", fake_forecast)

    sales_forecast.run(tmp_path / "unused.csv", tmp_path, future_months=3)
    metrics = json.loads((tmp_path / "metrics.json").read_text())
    future = pd.read_csv(tmp_path / "future_forecast.csv")

    assert metrics["r2_score"] == pytest.approx(1 - 24 / 1150)
    assert "k2_score" not in metrics
    assert len(forecast_calls[1][0]) == 96
    assert len(forecast_calls[2][0]) == 120
    assert list(future["month"]) == ["2026-01-01", "2026-02-01", "2026-03-01"]
    assert (future["lower_usd"] <= future["prediction_usd"]).all()
    assert (future["prediction_usd"] <= future["upper_usd"]).all()


def test_future_horizon_must_be_positive(tmp_path):
    with pytest.raises(ValueError, match="at least one month"):
        sales_forecast.run(tmp_path / "unused.csv", tmp_path, future_months=0)
