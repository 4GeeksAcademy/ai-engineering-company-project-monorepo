"""Pandas analysis pipeline for operational telemetry metrics."""

from __future__ import annotations

from datetime import datetime

import pandas as pd
from sqlalchemy import text
from sqlmodel import Session


def _load_events(
    session: Session,
    start_date: datetime,
    end_date: datetime,
    columns: str,
    event_types: tuple[str, ...] | None = None,
) -> pd.DataFrame:
    """Load only the SQL-filtered rows needed by one metric."""
    event_filter = ""
    parameters: dict[str, object] = {
        "start_date": start_date,
        "end_date": end_date,
    }
    if event_types:
        placeholders = []
        for index, event_type in enumerate(event_types):
            parameter_name = f"event_type_{index}"
            placeholders.append(f":{parameter_name}")
            parameters[parameter_name] = event_type
        event_filter = f" AND event_type IN ({', '.join(placeholders)})"

    query = text(
        f"SELECT {columns} FROM telemetry_events "
        "WHERE timestamp >= :start_date AND timestamp < :end_date"
        f"{event_filter}"
    )
    return pd.read_sql_query(query, session.connection(), params=parameters)


def event_volume_by_day(
    session: Session,
    start_date: datetime,
    end_date: datetime,
) -> list[dict]:
    """Count telemetry events by UTC day and event type."""
    frame = _load_events(session, start_date, end_date, "timestamp, event_type")
    if frame.empty:
        return []

    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True)
    frame["date"] = frame["timestamp"].dt.date
    result = (
        frame.groupby(["date", "event_type"])
        .size()
        .rename("event_count")
        .reset_index()
        .sort_values(["date", "event_type"])
    )
    result["date"] = result["date"].astype(str)
    return result.to_dict(orient="records")


def error_rate_by_type(
    session: Session,
    start_date: datetime,
    end_date: datetime,
) -> list[dict]:
    """Calculate per-day error volume and rate for every event type."""
    frame = _load_events(session, start_date, end_date, "timestamp, event_type, level")
    if frame.empty:
        return []

    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True)
    frame["date"] = frame["timestamp"].dt.date
    frame["is_error"] = (
        frame["level"].eq("error")
        | frame["event_type"].str.endswith("_failed", na=False)
        | frame["event_type"].str.endswith("_rejected", na=False)
    )

    result = frame.groupby(["date", "event_type"]).agg(
        total_events=("event_type", "count"),
        error_events=("is_error", "sum"),
    ).reset_index()
    result["error_rate"] = result["error_events"] / result["total_events"]
    result["error_rate"] = result["error_rate"].round(4)
    result["date"] = result["date"].astype(str)
    return result.sort_values(["date", "event_type"])[
        ["date", "event_type", "total_events", "error_events", "error_rate"]
    ].to_dict(orient="records")


def latency_by_day(
    session: Session,
    start_date: datetime,
    end_date: datetime,
) -> list[dict]:
    """Calculate average and p95 API latency by UTC day."""
    frame = _load_events(
        session,
        start_date,
        end_date,
        "timestamp, value",
        ("api_latency_recorded",),
    )
    if frame.empty:
        return []

    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True)
    frame["date"] = frame["timestamp"].dt.date
    frame["value"] = pd.to_numeric(frame["value"], errors="coerce")
    frame = frame.dropna(subset=["value"])
    if frame.empty:
        return []

    result = frame.groupby("date").agg(
        average_ms=("value", "mean"),
        p95_ms=("value", lambda values: values.quantile(0.95)),
    ).reset_index()
    result["average_ms"] = result["average_ms"].round(2)
    result["p95_ms"] = result["p95_ms"].round(2)
    result["date"] = result["date"].astype(str)
    return result.sort_values("date").to_dict(orient="records")
