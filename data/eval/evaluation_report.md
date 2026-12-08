# HealthCore Revenue Forecast Evaluation

## Scope

Five expanding folds use only 2016-2023 consolidated monthly revenue, with 12 validation months each. The 2024-2025 holdout is not used for fitting, scoring, or model selection. Each forest and trend are fitted separately within its training window. Validation is recursively forecast from that window: no observed validation target supplies a lag or rolling feature. Training errors are in-sample, on the fitted rows after the 12-month lag warm-up.

## Results

- train_mae_usd: $41,517.72 +/- $4,319.65
- train_rmse_usd: $53,930.75 +/- $8,707.07
- validation_mae_usd: $152,507.88 +/- $66,287.15
- validation_rmse_usd: $185,336.36 +/- $84,850.73

| Train period | Validation period | Train MAE | Train RMSE | Validation MAE | Validation RMSE | Bias (forecast - actual) |
|---|---|---:|---:|---:|---:|---:|
| 2016-01 to 2018-12 | 2019-01 to 2019-12 | $40,292 | $48,509 | $66,445 | $78,600 | $-13,952 |
| 2016-01 to 2019-12 | 2020-01 to 2020-12 | $34,412 | $41,935 | $265,209 | $331,150 | $258,016 |
| 2016-01 to 2020-12 | 2021-01 to 2021-12 | $46,685 | $65,440 | $170,077 | $202,315 | $54,352 |
| 2016-01 to 2021-12 | 2022-01 to 2022-12 | $45,291 | $62,170 | $147,371 | $184,554 | $99,323 |
| 2016-01 to 2022-12 | 2023-01 to 2023-12 | $40,908 | $51,600 | $113,436 | $130,063 | $-27,388 |

Mean normalized training RMSE: 2.04%; mean normalized validation RMSE: 6.40%.

MAE is the primary Finance-facing metric because it is an average absolute monthly error in USD. RMSE also penalizes larger misses and is reported alongside it. The briefing does not specify whether overestimation or underestimation costs more; signed bias is reported without assuming symmetric business costs.

The learning curve compares expanding windows with different validation years, so changes reflect both training size and time-period shifts; it cannot isolate the effect of sample size. Fold standard deviations are descriptive, not confidence intervals, because the expanding training windows overlap.

## Diagnosis

**Overfitting (provisional).** Test stronger forest regularization, starting with a larger min_samples_leaf, using only training-period rolling-origin folds; leave the final holdout untouched.

This screening rule is an engineering heuristic, not a Finance-approved threshold: if both mean normalized training and validation RMSE exceed 3%, classify underfitting; otherwise classify overfitting if validation exceeds training by more than two percentage points and 50%; otherwise classify reasonably well fitted. Examine per-fold gaps and trend shifts before relying on this label. A single time series and five overlapping folds cannot conclusively distinguish structural change from model variance.

## Operational limits

Finance's acceptable error and asymmetric cost are not specified. The dataset ends in 2025, so current decisions require authorized newer data and renewed rolling-origin validation. Regional visit-mix PSI cannot be measured from consolidated-only observations. Human review, access controls, auditability, retention and jurisdiction safeguards remain required before staging or operational use.
