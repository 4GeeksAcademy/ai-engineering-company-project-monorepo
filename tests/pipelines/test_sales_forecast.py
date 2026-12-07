import json

import numpy as np
import pandas as pd
import pytest
from sklearn.ensemble import RandomForestRegressor

from scripts.sales_forecast import (
    FEATURES,
    evaluate,
    load_sales,
    make_features,
    normalized_gini,
    population_stability_index,
    recursive_forecast,
    run,
    split_sales,
    training_features,
)


@pytest.fixture
def sales_file(tmp_path):
    dates = pd.date_range("2016-01-01", "2025-12-01", freq="MS")
    frame = pd.DataFrame({
        "month": dates.strftime("%Y-%m-%d"),
        "revenue_usd": np.arange(120, dtype=float) + 100,
        "covers_served": 10,
        "avg_ticket_usd": 10,
        "market": "consolidated",
    })
    path = tmp_path / "sales.csv"
    frame.to_csv(path, index=False)
    return path


def test_split_and_causal_features(sales_file):
    train, test = split_sales(load_sales(sales_file))
    assert len(train) == 96 and len(test) == 24
    assert train.index.max() < test.index.min()
    features, target = training_features(train)
    assert features.iloc[0]["lag_1"] == train["revenue_usd"].iloc[11]
    assert features.iloc[0]["lag_12"] == train["revenue_usd"].iloc[0]
    assert features.iloc[0]["mean_3"] == train["revenue_usd"].iloc[9:12].mean()
    assert target.iloc[0] == train["revenue_usd"].iloc[12]
    altered = train.copy()
    altered.iloc[12:, altered.columns.get_loc("revenue_usd")] += 1000
    assert training_features(altered)[0].iloc[0].equals(features.iloc[0])


@pytest.mark.parametrize("change", ["missing_column", "null", "zero", "missing_month", "bad_date", "duplicate"])
def test_rejects_invalid_data(sales_file, change):
    frame = pd.read_csv(sales_file)
    if change == "missing_column":
        frame = frame.drop(columns="market")
    elif change == "null":
        frame.loc[0, "avg_ticket_usd"] = np.nan
    elif change == "zero":
        frame.loc[0, "revenue_usd"] = 0
    elif change == "missing_month":
        frame = frame.iloc[1:]
    elif change == "bad_date":
        frame.loc[0, "month"] = "2016-01-02"
    else:
        frame.loc[0, "month"] = frame.loc[1, "month"]
    frame.to_csv(sales_file, index=False)
    with pytest.raises(ValueError):
        load_sales(sales_file)


def test_forecast_does_not_consume_test_values(sales_file):
    train, test = split_sales(load_sales(sales_file))
    x, y = training_features(train)
    model = RandomForestRegressor(n_estimators=10, random_state=42).fit(x, y)
    result = recursive_forecast(model, train, test.index)
    first = result.iloc[0]["prediction"]
    history = pd.concat([train["revenue_usd"], pd.Series([first], index=test.index[:1])])
    expected = model.predict(pd.DataFrame([make_features(history, test.index[1])], columns=FEATURES))[0]
    assert result.iloc[1]["prediction"] == pytest.approx(expected)
    assert (result["lower"] <= result["upper"]).all()


def test_metrics_have_meaningful_extremes():
    actual = np.array([1.0, 2.0, 3.0, 4.0])
    assert normalized_gini(actual, actual) == pytest.approx(1)
    assert normalized_gini(actual, -actual) == pytest.approx(-1)
    assert normalized_gini(actual, np.ones(4)) == pytest.approx(0)
    assert population_stability_index(actual, actual) == pytest.approx(0)
    assert population_stability_index(actual, actual + 10) > 0


def test_k2_on_test_residuals():
    residuals = np.array([1, 2, 1, 3, 5, 2, 2, 4, 1, 8, 2, 3,
                          2, 3, 1, 4, 1, 2, 6, 3, 2, 1, 3, 10])
    actual = np.arange(100.0, 124.0)
    train = pd.DataFrame({"revenue_usd": np.arange(50.0, 146.0)})
    test = pd.DataFrame({"revenue_usd": actual})
    forecast = pd.DataFrame({"prediction": actual - residuals})
    metrics = evaluate(train, test, forecast)
    assert metrics["k2_score"] == pytest.approx(16.395514805300678)
    assert metrics["k2_pvalue"] == pytest.approx(0.000275270198506564)


def test_k2_rejects_constant_residuals():
    train = pd.DataFrame({"revenue_usd": np.arange(50.0, 146.0)})
    test = pd.DataFrame({"revenue_usd": np.arange(100.0, 124.0)})
    forecast = pd.DataFrame({"prediction": test["revenue_usd"] - 1})
    with pytest.raises(ValueError, match="K2 requiere"):
        evaluate(train, test, forecast)


def test_end_to_end_produces_evidence(sales_file, tmp_path):
    output = tmp_path / "output"
    metrics = run(sales_file, output)
    assert metrics["mse_usd2"] > 0
    assert np.isfinite(metrics["k2_score"])
    assert 0 <= metrics["k2_pvalue"] <= 1
    assert json.loads((output / "metricas.json").read_text()) == metrics
    predictions = pd.read_csv(output / "predicciones.csv")
    assert len(predictions) == 24
    assert set(predictions.columns) == {"month", "prediction", "lower", "upper", "actual"}
    for name in ("modelo.joblib", "predicciones.png", "descomposicion_entrenamiento.png"):
        assert (output / name).stat().st_size > 0
