from datetime import datetime, timezone

import pytest

from data.pipelines.pipeline import transform_clinic_month_task


MONTH_START = datetime(2026, 12, 1, tzinfo=timezone.utc)
MONTH_END = datetime(2027, 1, 1, tzinfo=timezone.utc)


def transform(rows):
    return transform_clinic_month_task.fn(
        rows,
        MONTH_START,
        MONTH_END,
        source_event_count=len(rows),
    )


def test_total_supply_cost_matches_hand_calculated_kpi():
    rows = [
        {"timestamp": MONTH_START, "event_type": "inbound_order_created", "tags": {
            "eventId": "in-1", "clinic_id": "austin-north", "country": "US", "total_cost": "240.50"}},
        {"timestamp": MONTH_START, "event_type": "inbound_order_created", "tags": {
            "eventId": "in-2", "clinic_id": "austin-north", "country": "US", "total_cost": 59.50}},
    ]

    result = transform(rows)

    assert result[0]["total_supply_cost"] == 300.0
    assert result[0]["currency"] == "USD"


def test_supply_consumption_stockout_and_expiry_counts_are_computed():
    rows = [
        {"timestamp": MONTH_START, "event_type": "outbound_order_created", "tags": {
            "eventId": "out-1", "clinic_id": "london-west", "country": "UK"}},
        {"timestamp": MONTH_START, "event_type": "outbound_order_created", "tags": {
            "eventId": "out-2", "clinic_id": "london-west", "country": "UK"}},
        {"timestamp": MONTH_START, "event_type": "stock_threshold_triggered", "tags": {
            "eventId": "stock-1", "clinic_id": "london-west", "country": "UK"}},
        {"timestamp": MONTH_START, "event_type": "supply_expiry_flagged", "tags": {
            "eventId": "expiry-1", "clinic_id": "london-west", "country": "UK"}},
    ]

    result = transform(rows)

    assert result[0]["supply_consumption_count"] == 2
    assert result[0]["critical_stockout_count"] == 1
    assert result[0]["expiry_risk_count"] == 1


def test_duplicate_source_event_is_counted_once():
    duplicate = {"timestamp": MONTH_START, "event_type": "outbound_order_created", "tags": {
        "eventId": "out-1", "clinic_id": "austin-north", "country": "US"}}

    result = transform([duplicate, duplicate])

    assert result[0]["supply_consumption_count"] == 1


def test_malformed_rows_are_rejected_without_database_or_api():
    with pytest.raises(TypeError, match="list of telemetry event dictionaries"):
        transform("not-a-row-list")

    with pytest.raises(TypeError, match="every telemetry event"):
        transform(["not-an-event"])
