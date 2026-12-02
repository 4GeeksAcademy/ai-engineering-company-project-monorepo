from datetime import date
from decimal import Decimal
from data.pipelines.pipeline import transform_weekly_location_performance

def purchase(cost=100):
    return {
        "event_type": "inbound_order_created",
        "tags": {
            "location_id": 1,
            "country": "CO",
            "currency": "COP",
            "product_id": 1,
            "inbound_order_id": 1,
            "quantity": 10,
            "unit_cost": cost,
        },
    }

def transform(events):
    return transform_weekly_location_performance.fn(
        events,
        [{"location_id": "1", "country": "CO"}],
        date(2026, 11, 23),
    )

def test_identical_duplicates():
    result = transform([purchase(), purchase()])
    assert result["duplicate_count"] == 1
    assert result["errors"] == []
    assert result["rows"][0]["total_purchase_cost"] == Decimal("1000")

def test_conflicting_duplicates():
    result = transform([purchase(100), purchase(200)])
    assert result["duplicate_count"] == 0
    assert len(result["errors"]) == 1
    assert "Conflicto" in result["errors"][0]

def test_purchase_cost():
    result = transform([purchase()])
    assert result["errors"] == []
    assert result["rows"][0]["total_purchase_cost"] == Decimal("1000")


def test_all_five_kpis():
    base = purchase()["tags"]

    events = [
        purchase(100),
        {
            "event_type": "stock_waste_registered",
            "tags": dict(
                base,
                outbound_order_id=2,
                quantity=2,
                unit_cost=100,
            ),
        },
        {
            "event_type": "stock_threshold_triggered",
            "tags": dict(base, outbound_order_id=3),
        },
        {
            "event_type": "ingredient_price_variance_detected",
            "tags": dict(base, supplier_key="test"),
        },
    ]

    result = transform(events)
    row = result["rows"][0]

    assert result["errors"] == []
    assert row["total_purchase_cost"] == Decimal("1000")
    assert row["total_waste_cost"] == Decimal("200")
    assert row["waste_ratio"] == Decimal("0.2")
    assert row["stockout_events_count"] == 1
    assert row["price_alert_events_count"] == 1


def test_missing_cost():
    event = purchase()
    del event["tags"]["unit_cost"]

    result = transform([event])
    assert len(result["errors"]) == 1
    assert "Coste ausente" in result["errors"][0]


from data.pipelines.pipeline import (
    calculate_purchase_or_waste_cost,
    calculate_waste_ratio,
)
import pytest


def test_calculate_purchase_cost():
    assert calculate_purchase_or_waste_cost.fn(
        {"quantity": 10, "unit_cost": 100}
    ) == Decimal("1000")


def test_calculate_waste_cost_invalid():
    with pytest.raises(ValueError):
        calculate_purchase_or_waste_cost.fn(
            {"quantity": -2, "unit_cost": 100}
        )


def test_calculate_waste_ratio():
    assert calculate_waste_ratio.fn(
        Decimal("200"), Decimal("1000")
    ) == Decimal("0.2")


def test_waste_ratio_without_purchases():
    assert calculate_waste_ratio.fn(
        Decimal("0"), Decimal("0")
    ) == Decimal("0")
