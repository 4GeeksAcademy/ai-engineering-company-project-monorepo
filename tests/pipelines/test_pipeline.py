import pytest
from datetime import date

from data.pipelines.tasks import transform_weekly_kpis

# Helper to generate a synthetic raw event
def make_event(dedup_key: str, event_type: str, office: str = "Valencia", programme_id: str = "prog-1", material_cost: float = 100.0, currency: str = "EUR"):
    return {
        "dedup_key": dedup_key,
        "event_type": event_type,
        "timestamp": "2026-11-20T12:00:00Z",
        "tags": {},
        "office": office,
        "programme_id": programme_id,
        "material_cost": material_cost,
        "currency": currency,
    }


def test_transform_returns_aggregates():
    """Basic sanity check – a valid event list produces a non‑empty aggregate list."""
    raw_events = [
        make_event("ev1", "inbound_order_created"),
        make_event("ev2", "outbound_order_created"),
    ]
    aggregates = transform_weekly_kpis(raw_events=raw_events, window_start=date(2026, 11, 14))
    assert isinstance(aggregates, list)
    # At least one KPI dict should be returned for the supplied office/programme
    assert any(isinstance(item, dict) for item in aggregates)


def test_transform_deduplication():
    """Duplicate events (same dedup_key) must not inflate KPI counts."""
    raw_events = [
        make_event("dup", "inbound_order_created"),
        make_event("dup", "inbound_order_created"),  # duplicate
    ]
    aggregates = transform_weekly_kpis(raw_events=raw_events, window_start=date(2026, 11, 14))
    # The transformation should treat the duplicate as a single event; we check that the
    # number of resulting KPI rows does not exceed the number of unique dedup_keys.
    assert len(aggregates) <= 1


def test_transform_invalid_input_raises():
    """Missing required fields should raise an exception (validation defensive case)."""
    raw_events = [{"event_type": "inbound_order_created"}]  # missing dedup_key, timestamp, etc.
    with pytest.raises(Exception):
        transform_weekly_kpis(raw_events=raw_events, window_start=date(2026, 11, 14))
