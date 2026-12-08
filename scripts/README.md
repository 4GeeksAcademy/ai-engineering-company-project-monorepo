# `scripts` folder

This folder contains **helper scripts** for the monorepo: development automation, maintenance utilities, repetitive tasks (setup, lint, migrations, data generation, etc.), and internal tooling.

- **Main purpose**: group support tools that do not belong to a specific app, agent, or pipeline but make the team’s work easier.
- **Recommendation**: document each script (what it does, parameters, requirements, usage examples) and keep them reproducible (and safe) across environments.

## Nightly telemetry export

Run `python scripts/nightly_export.py` directly. It exports the previous UTC day from `telemetry_events` to `data/raw/telemetry_YYYY-MM-DD.csv`, triggers the existing supply pipeline subprocess, and records the run in `job_runs`. Set `TARGET_DATE=YYYY-MM-DD` to test an arbitrary date. The cron entry is documented in `infra/nightly-export.crontab`.

## HealthCore sales forecasting experiment

`sales_forecast.py` uses the official [HealthCore briefing and CSV](https://github.com/4GeeksAcademy/ai-engineering-syllabus/tree/main/content/contexts/sales-forecasting/healthcore). Place the unchanged `healthcore_sales.csv` at `data/raw/healthcore_sales.csv`, then run from the repository root:

```bash
uv sync --locked
uv run python scripts/sales_forecast.py
uv run python -m pytest -q tests/pipelines/test_sales_forecast.py
```

Alternatively, `--input PATH` selects another copy of the official CSV and `--output PATH` changes the default `artifacts/sales-forecast` output directory. The CSV's official Git blob SHA is `c3bbcd56fedae061d4c540c250b20933016a8ff0`. The pipeline validates the exact columns, consolidated region, positive target and complete monthly coverage. It rejects missing target values and dates instead of fabricating observations. Visits and average revenue per visit are not used as predictors, so missing values in those unused columns need no imputation. Same-month visits and average revenue are not known in advance and would leak the target.

After evaluation, the script refits on all 120 observed months and writes a separate `future_forecast.csv` and `future_forecast.png`, starting in January 2026. `--future-months N` changes the default 24-month horizon. Its shaded range uses the 90th percentile of holdout relative errors and is not a guaranteed prediction interval. The holdout metrics are computed before this refit and do not use the refitted model. Forecast horizons longer than the 24-month holdout have not been evaluated. The input ends in December 2025, so some forecast months are already historical and the results must not be used for current decisions without newer data and a revised validation of the input period.

The first 96 months (2016-2023) train the model; the last 24 (2024-2025) are held out. The model uses log revenue, a linear trend, and a seeded Random Forest on trend residuals, using lag 1, lag 12, the prior three months' mean and standard deviation, and cyclical month features. The linear trend helps extrapolate growth, which trees alone cannot do. Lag and rolling values are causal, and all 24 holdout predictions are recursive: earlier forecasts, never observed holdout revenue, supply subsequent lags. Random Forest is a comparatively explainable starting point for only 96 training observations and limited tuning time; this is not evidence that it outperforms XGBoost. Tree splits do not require magnitude scaling; the separate trend regression has one time feature, and the log transform normalizes revenue-derived inputs.

The script writes a training-only multiplicative trend/seasonal/residual decomposition, a holdout forecast plot, forecast CSV and JSON metrics. On the official data, the training decomposition estimates the July-August factor at 0.829 (about 17.1% below trend) and October-December at 1.134 (about 13.4% above trend). The latter is below the briefing's stated 15-20% uplift; the decomposition's estimated factors should not be represented as exact confirmation of that claim.

The shaded range uses the 90th percentile of absolute relative errors from a separate recursive 24-month calibration forecast: fit on 2016-2021, predict 2022-2023. It is an empirical variability range, not a statistically guaranteed prediction interval. The test data do not determine its width. Test coverage is reported separately; 100% coverage on 24 months does not imply future coverage.

### Metrics and limitations

- **MSE**, in USD squared, is the mean squared holdout error. **RMSE** is its square root in USD; RMSE as a percentage of mean actual revenue, MAE, and WAPE help Finance interpret scale and error. A low MSE alone says nothing about bias, drift, coverage, or the usefulness of a forecast compared with a baseline.
- **Revenue PSI** compares the test revenue distribution with training revenue using training-decile bins and 0.5-count smoothing. It measures distribution shift, not prediction accuracy. The requested US/UK visit-mix PSI cannot be computed because this CSV has only consolidated rows; revenue PSI is not a substitute for regional mix PSI.
- **Normalized revenue Gini** compares the ranking of holdout months by prediction with the perfect ranking by actual revenue. It measures ranking, not dollar accuracy or the ability to identify an atypical drop. Ties are resolved by chronological order.
- **R²** compares holdout squared error with the error from predicting the holdout mean for every month. A score of 1 is perfect, 0 matches that mean baseline, and a negative score is worse; it is not an error percentage or a guarantee of future performance. The holdout mean is an evaluation reference, not a forecast available in advance.
- **Seasonal-naive baseline** repeats each of the last 12 training months for both holdout years, without using observed test revenue. Compare its MAE and WAPE with the model's before drawing conclusions.

The official reference run produced MSE 7,792,816,532 USD², RMSE $88,277 (2.62% of mean monthly test revenue), MAE $70,936, WAPE 2.11%, revenue PSI 1.619, normalized Gini 0.934, and R² 0.9384. Baseline WAPE was 6.14%. These results describe one historical holdout, not a guarantee of future performance. An acceptable error threshold is **Not specified**, the data end in 2025, and Finance should review data currency, drift, suitability and controls before any dashboard or decision use. Treat even aggregate financial data as sensitive; establish access, audit, retention and jurisdiction controls before operational use and assess applicable HIPAA and UK GDPR requirements rather than assuming aggregation alone removes obligations.

## Revenue model evaluation

Run the evaluation from the repository root after the official CSV is in place:

```bash
uv run --locked python -m scripts.evaluate_sales_forecast
uv run --locked python -m pytest -q tests/pipelines/test_sales_forecast_evaluation.py
```

The evaluator writes `evaluation_report.md`, `evaluation_metrics.json`, and `learning_curve.png` to `data/eval/`; `--input` and `--output` override these paths. Five expanding folds cover the 2016-2023 training period only. Each validation window is recursively forecast from its own training window, and the 2024-2025 holdout remains untouched. The report compares training and validation MAE and RMSE, summarizes fold variability and signed bias, and records a provisional diagnostic and corresponding next action. Different validation periods mean the learning curve mixes training-size and time-period effects. Its 3% diagnostic screen is a heuristic, not a Finance-approved threshold; the briefing does not specify which direction of forecast error is more costly.

> _Spanish version: [README.es.md](./README.es.md)._
