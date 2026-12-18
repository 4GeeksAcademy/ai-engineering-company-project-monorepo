"""Aggregation and metrics computation on valid incident records."""

from __future__ import annotations

from packages.shared.models import (
    SCORE_LABELS,
    AnalysisMetrics,
    IncidentRecord,
    InvalidReason,
    SatisfactionMetrics,
    ValidationError,
)


def classify_invalid_records(
    records: list[IncidentRecord],
    errors_map: dict[str, list[InvalidReason]],
) -> list[ValidationError]:
    """Build a flat list of validation errors for invalid records."""
    result: list[ValidationError] = []
    for rec in records:
        errs = errors_map.get(rec.incident_id, [])
        if errs:
            # Only report the first error per record for counting purposes
            result.append(ValidationError(
                incident_id=rec.incident_id, reason=errs[0]))
    return result


def compute_invalid_breakdown(
    validation_errors: list[ValidationError],
) -> dict[str, int]:
    """Count how many records triggered each invalid reason."""
    breakdown: dict[str, int] = {}
    for err in validation_errors:
        key = err.reason.value
        breakdown[key] = breakdown.get(key, 0) + 1
    return breakdown


def _compute_category_breakdown(records: list[IncidentRecord]) -> dict[str, int]:
    breakdown: dict[str, int] = {}
    for rec in records:
        breakdown[rec.category] = breakdown.get(rec.category, 0) + 1
    return breakdown


def _compute_status_breakdown(records: list[IncidentRecord]) -> dict[str, int]:
    breakdown: dict[str, int] = {}
    for rec in records:
        breakdown[rec.status] = breakdown.get(rec.status, 0) + 1
    return breakdown


def _compute_country_breakdown(records: list[IncidentRecord]) -> dict[str, int]:
    breakdown: dict[str, int] = {}
    for rec in records:
        breakdown[rec.country] = breakdown.get(rec.country, 0) + 1
    return breakdown


def _compute_satisfaction(records: list[IncidentRecord]) -> SatisfactionMetrics:
    """Compute satisfaction metrics from closed records with scores."""
    closed_records = [r for r in records if r.status == "CLOSED"]
    scored = [r for r in closed_records if (
        r.satisfaction_score or "").strip()]

    total_closed = len(closed_records)
    scored_count = len(scored)

    distribution: dict[int, int] = {}
    total_score = 0
    for rec in scored:
        score = int(rec.satisfaction_score)  # type: ignore[arg-type]
        distribution[score] = distribution.get(score, 0) + 1
        total_score += score

    average = round(total_score / scored_count, 2) if scored_count > 0 else 0.0

    return SatisfactionMetrics(
        scored_count=scored_count,
        total_closed=total_closed,
        average_score=average,
        score_distribution=distribution,
    )


def compute_metrics(
    records: list[IncidentRecord],
    validation_errors: list[ValidationError],
) -> AnalysisMetrics:
    """Compute all analysis metrics from valid/invalid record sets."""
    valid_ids = {r.incident_id for r in records} - \
        {e.incident_id for e in validation_errors}
    valid_records = [r for r in records if r.incident_id in valid_ids]

    invalid_breakdown = compute_invalid_breakdown(validation_errors)

    category_bd = _compute_category_breakdown(valid_records)
    status_bd = _compute_status_breakdown(valid_records)
    country_bd = _compute_country_breakdown(valid_records)
    satisfaction = _compute_satisfaction(valid_records)

    return AnalysisMetrics(
        total_processed=len(records),
        valid_count=len(valid_records),
        invalid_count=len(validation_errors),
        invalid_breakdown=invalid_breakdown,
        category_breakdown=category_bd,
        status_breakdown=status_bd,
        country_breakdown=country_bd,
        satisfaction=satisfaction,
    )


def percent_str(part: int, total: int) -> str:
    """Format a percentage string like ``31.9%``."""
    if total == 0:
        return "0.0%"
    return f"{(part / total) * 100:.1f}%"
