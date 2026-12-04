from __future__ import annotations
from main import app
from data.pipelines.pipeline import transform_clinic_month_task

from datetime import datetime, timezone
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def test_reporting_routes_require_authentication(client) -> None:
    assert client.get("/reporting/pipeline-runs/latest").status_code == 401
    assert client.post("/reporting/pipeline-runs").status_code == 401
    assert client.get(
        "/reporting/monthly-clinic-supply-performance").status_code == 401


def test_transform_builds_exact_clinic_month_kpis() -> None:
    month = datetime(2026, 12, 1, tzinfo=timezone.utc)
    rows = [
        {
            "timestamp": month,
            "event_type": "inbound_order_created",
            "tags": {
                "eventId": "inbound-1",
                "clinic_id": "austin-north",
                "country": "US",
                "total_cost": 240.50,
            },
        },
        {
            "timestamp": month,
            "event_type": "outbound_order_created",
            "tags": {"eventId": "outbound-1", "clinic_id": "austin-north", "country": "US"},
        },
        {
            "timestamp": month,
            "event_type": "outbound_order_created",
            "tags": {"eventId": "outbound-2", "clinic_id": "austin-north", "country": "US"},
        },
        {
            "timestamp": month,
            "event_type": "stock_threshold_triggered",
            "tags": {"eventId": "stock-1", "clinic_id": "austin-north", "country": "US"},
        },
        {
            "timestamp": month,
            "event_type": "supply_expiry_flagged",
            "tags": {"eventId": "expiry-1", "clinic_id": "austin-north", "country": "US"},
        },
        {
            "timestamp": month,
            "event_type": "outbound_order_created",
            "tags": {"eventId": "outbound-1", "clinic_id": "austin-north", "country": "US"},
        },
    ]

    result = transform_clinic_month_task.fn(
        rows,
        month,
        datetime(2027, 1, 1, tzinfo=timezone.utc),
        source_event_count=len(rows),
    )

    assert result == [{
        "clinic_id": "austin-north",
        "country": "US",
        "month_start": "2026-12-01",
        "total_supply_cost": 240.5,
        "supply_consumption_count": 2,
        "critical_stockout_count": 1,
        "expiry_risk_count": 1,
        "currency": "USD",
    }]
