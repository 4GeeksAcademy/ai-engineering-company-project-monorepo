import numpy as np
import pandas as pd
import pytest
from sklearn.ensemble import RandomForestRegressor

from scripts.regression_model_eval import evaluate_folds, fold_evaluation, save_results, temporal_splits


@pytest.fixture
def train():
    return pd.DataFrame(
        {"revenue_usd": np.arange(96, dtype=float) + 100},
        index=pd.date_range("2016-01-01", "2023-12-01", freq="MS"),
    )


def test_folds_preserve_chronology_and_horizon(train):
    folds = list(temporal_splits(train))
    assert len(folds) == 5
    for fitting, validation in folds:
        assert np.array_equal(fitting, np.arange(fitting[-1] + 1))
        assert fitting[-1] + 1 == validation[0]
        assert len(validation) == 24
        assert validation[-1] < len(train)
        assert train.index[fitting[-1]] < train.index[validation[0]]
    assert [len(fitting) for fitting, _ in folds] == [24, 36, 48, 60, 72]


def test_forecast_does_not_use_validation_actuals(train):
    fitting, validation = next(temporal_splits(train))
    model = RandomForestRegressor(n_estimators=5, random_state=42)
    original_metrics, original = fold_evaluation(train, fitting, validation, model)
    changed = train.copy()
    changed.iloc[validation, 0] += 10000
    changed_metrics, after = fold_evaluation(changed, fitting, validation, model)
    np.testing.assert_array_equal(original.to_numpy(), after.to_numpy())
    assert original_metrics["train_mae"] == changed_metrics["train_mae"]
    assert original_metrics["validation_mae"] != changed_metrics["validation_mae"]


def test_rejects_nonchronological_data(train):
    with pytest.raises(ValueError, match="orden cronológico"):
        list(temporal_splits(train.iloc[::-1]))


def test_synthetic_evaluation_outputs(train, tmp_path):
    model = RandomForestRegressor(n_estimators=5, random_state=42)
    folds = evaluate_folds(train, model)
    save_results(folds, tmp_path)
    assert len(pd.read_csv(tmp_path / "fold_metrics.csv")) == 5
    assert (tmp_path / "learning_curve.png").stat().st_size > 0
    assert "Diagnóstico y acción correctiva" in (tmp_path / "evaluation_report.md").read_text()
