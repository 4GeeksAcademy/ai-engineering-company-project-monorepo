from sqlalchemy import text
from prefect import flow, task, get_run_logger
import argparse
import hashlib
import json
import sys

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from services.database import get_engine


EVENT_TYPES = (
    "inbound_order_created",
    "outbound_order_created",
    "stock_waste_registered",
    "stock_threshold_triggered",
    "ingredient_price_variance_detected",
)

CURRENCIES = {
    "CO": "COP",
    "US": "USD",
}


def previous_week():
    today = datetime.now(timezone.utc).date()
    return today - timedelta(days=today.weekday() + 7)


def source_hash(data):
    payload = json.dumps(
        data, sort_keys=True, default=str
    )
    return hashlib.sha256(payload.encode()).hexdigest()


def transformation_cache_key(context, parameters):
    return source_hash({
        "version": "1.2",
        "parameters": parameters,
    })

# Tres reintentos para recuperar fallos temporales
# de conexión con PostgreSQL/Supabase.


@task(
    retries=3,
    retry_delay_seconds=[10, 30, 60],
)
def extract_telemetry_events(week_start: date):
    start = datetime.combine(
        week_start,
        datetime.min.time(),
        tzinfo=timezone.utc,
    )
    end = start + timedelta(days=7)

    query = text("""
        SELECT timestamp, event_type, tags
        FROM telemetry_events
        WHERE timestamp >= :start
          AND timestamp < :end
          AND event_type IN (
              'inbound_order_created',
              'outbound_order_created',
              'stock_waste_registered',
              'stock_threshold_triggered',
              'ingredient_price_variance_detected'
          )
        ORDER BY timestamp, event_type
    """)

    with get_engine().connect() as connection:
        events = [
            dict(row)
            for row in connection.execute(
                query,
                {"start": start, "end": end},
            ).mappings()
        ]

        locations = [{'location_id': 'COL-01', 'country': 'CO'}, {'location_id': 'COL-02', 'country': 'CO'}, {'location_id': 'COL-03', 'country': 'CO'}, {'location_id': 'COL-04', 'country': 'CO'}, {'location_id': 'COL-05', 'country': 'CO'}, {'location_id': 'COL-06', 'country': 'CO'}, {'location_id': 'COL-07', 'country': 'CO'}, {'location_id': 'COL-08', 'country': 'CO'}, {'location_id': 'COL-09', 'country': 'CO'}, {'location_id': 'COL-10', 'country': 'CO'}, {'location_id': 'FLA-01', 'country': 'US'}, {'location_id': 'FLA-02', 'country': 'US'}, {'location_id': 'FLA-03', 'country': 'US'}, {'location_id': 'FLA-04', 'country': 'US'}]


    return {
        "events": events,
        "locations": [dict(row) for row in locations],
    }

# La cache dura una hora y depende de los datos
# extraidos, los locales y la semana procesada.



@task
def calculate_purchase_or_waste_cost(props):
    quantity = Decimal(str(props["quantity"]))
    unit_cost = Decimal(str(props["unit_cost"]))

    if (
        not quantity.is_finite()
        or not unit_cost.is_finite()
        or quantity < 0
        or unit_cost < 0
    ):
        raise ValueError("Coste o cantidad invalidos")

    return quantity * unit_cost


@task
def calculate_waste_ratio(waste, purchases):
    return waste / purchases if purchases > 0 else Decimal("0")


@task(
    cache_key_fn=transformation_cache_key,
    cache_expiration=timedelta(hours=1),
    persist_result=True,
)
def transform_weekly_location_performance(
    events, locations, week_start
):
    rows = {}
    seen = {}
    errors = []
    duplicates = 0

    for location in locations:
        location_id = str(location["location_id"])
        country = location["country"]

        if location_id in rows:
            if rows[location_id]["country"] != country:
                raise ValueError(
                    "Conflicto de pais para el local "
                    + location_id
                )

        rows[location_id] = {
            "location_id": location_id,
            "country": country,
            "week_start": week_start,
            "total_purchase_cost": Decimal("0"),
            "total_waste_cost": Decimal("0"),
            "waste_ratio": Decimal("0"),
            "stockout_events_count": 0,
            "price_alert_events_count": 0,
            "currency": CURRENCIES[country],
        }

    for event in events:
        props = event["tags"] or {}
        event_type = event["event_type"]
        location_id = str(props.get("location_id"))
        country = props.get("country")

        if location_id not in rows:
            errors.append("Local desconocido: " + location_id)
            continue

        row = rows[location_id]

        if (
            country != row["country"]
            or props.get("currency") != row["currency"]
        ):
            errors.append(
                "Pais o moneda incorrectos: " + location_id
            )
            continue

        order_id = (
            props.get("inbound_order_id")
            if event_type in (
                "inbound_order_created",
                "ingredient_price_variance_detected",
            )
            else props.get("outbound_order_id")
        )

        if order_id is None or props.get("product_id") is None:
            errors.append("Evento sin identificador de negocio")
            continue

        key = (
            event_type,
            location_id,
            props.get("product_id"),
            order_id,
            props.get("supplier_key")
            if event_type == "ingredient_price_variance_detected"
            else None,
        )

        fingerprint = source_hash(props)

        if key in seen:
            if seen[key] == fingerprint:
                duplicates += 1
            else:
                errors.append(
                    f"Conflicto entre eventos de la orden {order_id}"
                )
            continue

        seen[key] = fingerprint

        if event_type in (
            "inbound_order_created",
            "stock_waste_registered",
        ):
            try:
                cost = calculate_purchase_or_waste_cost.fn(props)

            except (KeyError, ValueError, ArithmeticError):
                errors.append(
                    f"Coste ausente o invalido: "
                    f"{event_type}, orden {order_id}"
                )
                continue

            if event_type == "inbound_order_created":
                row["total_purchase_cost"] += cost
            else:
                row["total_waste_cost"] += cost

        elif event_type == "stock_threshold_triggered":
            row["stockout_events_count"] += 1

        elif event_type == "ingredient_price_variance_detected":
            row["price_alert_events_count"] += 1

    for row in rows.values():
        purchases = row["total_purchase_cost"]

        row["waste_ratio"] = calculate_waste_ratio.fn(
            row["total_waste_cost"], purchases
        )

    return {
        "rows": list(rows.values()),
        "errors": errors,
        "duplicate_count": duplicates,
        "records_processed": len(events),
    }

# Tres reintentos para recuperar fallos temporales
# durante la escritura en PostgreSQL.


@task(
    retries=3,
    retry_delay_seconds=[10, 30, 60],
)
def load_weekly_location_performance(rows):
    if not rows:
        return 0

    query = text("""
        INSERT INTO reporting.weekly_location_performance (
            location_id,
            country,
            week_start,
            total_purchase_cost,
            total_waste_cost,
            waste_ratio,
            stockout_events_count,
            price_alert_events_count,
            currency
        )
        VALUES (
            :location_id,
            :country,
            :week_start,
            :total_purchase_cost,
            :total_waste_cost,
            :waste_ratio,
            :stockout_events_count,
            :price_alert_events_count,
            :currency
        )
        ON CONFLICT (location_id, week_start)
        DO UPDATE SET
            country = EXCLUDED.country,
            total_purchase_cost = EXCLUDED.total_purchase_cost,
            total_waste_cost = EXCLUDED.total_waste_cost,
            waste_ratio = EXCLUDED.waste_ratio,
            stockout_events_count = EXCLUDED.stockout_events_count,
            price_alert_events_count = EXCLUDED.price_alert_events_count,
            currency = EXCLUDED.currency,
            computed_at = NOW()
        WHERE (
            weekly_location_performance.country,
            weekly_location_performance.total_purchase_cost,
            weekly_location_performance.total_waste_cost,
            weekly_location_performance.waste_ratio,
            weekly_location_performance.stockout_events_count,
            weekly_location_performance.price_alert_events_count,
            weekly_location_performance.currency
        ) IS DISTINCT FROM (
            EXCLUDED.country,
            EXCLUDED.total_purchase_cost,
            EXCLUDED.total_waste_cost,
            EXCLUDED.waste_ratio,
            EXCLUDED.stockout_events_count,
            EXCLUDED.price_alert_events_count,
            EXCLUDED.currency
        )
    """)

    with get_engine().begin() as connection:
        connection.execute(query, rows)

    return len(rows)


@task
def export_validation_snapshot(rows, run_id):
    output_dir = ROOT / "data" / "eval"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / f"weekly-{run_id}.json"

    output_file.write_text(
        json.dumps(
            rows,
            default=str,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    return str(output_file)

# Tres reintentos para proteger el registro de auditoria
# frente a fallos temporales de la base de datos.


@task(
    retries=3,
    retry_delay_seconds=[10, 30, 60],
)
def record_pipeline_run(metadata):
    params = dict(metadata)
    params["errors"] = json.dumps(
        params["errors"], default=str
    )

    query = text("""
        INSERT INTO reporting.pipeline_runs (
            run_id,
            started_at,
            finished_at,
            records_processed,
            status,
            errors,
            week_start,
            records_extracted,
            duplicate_count,
            rejected_count,
            rows_loaded,
            trigger,
            source_hash
        )
        VALUES (
            :run_id,
            :started_at,
            :finished_at,
            :records_processed,
            :status,
            CAST(:errors AS jsonb),
            :week_start,
            :records_extracted,
            :duplicate_count,
            :rejected_count,
            :rows_loaded,
            :trigger,
            :source_hash
        )
        ON CONFLICT (run_id)
        DO UPDATE SET
            finished_at = EXCLUDED.finished_at,
            records_processed = EXCLUDED.records_processed,
            status = EXCLUDED.status,
            errors = EXCLUDED.errors,
            records_extracted = EXCLUDED.records_extracted,
            duplicate_count = EXCLUDED.duplicate_count,
            rejected_count = EXCLUDED.rejected_count,
            rows_loaded = EXCLUDED.rows_loaded,
            source_hash = EXCLUDED.source_hash
    """)

    with get_engine().begin() as connection:
        connection.execute(query, params)

    return metadata



@flow(name="extract_location_telemetry")
def extract_location_telemetry_flow(week_start):
    return extract_telemetry_events(week_start)


@flow(name="transform_weekly_location_kpis")
def transform_weekly_location_kpis_flow(events, locations, week_start):
    return transform_weekly_location_performance(
        events, locations, week_start
    )


@flow(name="load_weekly_location_performance")
def load_weekly_location_performance_flow(rows):
    return load_weekly_location_performance(rows)



@flow(name="export_location_performance_snapshot")
def export_location_performance_flow(rows, run_id):
    return export_validation_snapshot(rows, run_id)


@flow(name="weekly_location_performance_flow")
def weekly_location_performance_flow(
    week_start: date | None = None,
    trigger: str = "manual",
):
    logger = get_run_logger()
    week_start = week_start or previous_week()

    if week_start.weekday() != 0:
        raise ValueError("week_start debe ser lunes")

    metadata = {
        "run_id": str(uuid4()),
        "started_at": datetime.now(timezone.utc),
        "finished_at": None,
        "records_processed": 0,
        "status": "Running",
        "errors": [],
        "week_start": week_start,
        "records_extracted": 0,
        "duplicate_count": 0,
        "rejected_count": 0,
        "rows_loaded": 0,
        "trigger": trigger,
        "source_hash": None,
    }

    lock_connection = None
    lock_acquired = False
    lock_key = week_start.toordinal()

    try:
        record_pipeline_run(metadata)

        lock_connection = get_engine().connect()
        lock_acquired = lock_connection.execute(
            text("SELECT pg_try_advisory_lock(:key)"),
            {"key": lock_key},
        ).scalar()

        if not lock_acquired:
            raise RuntimeError("Ya existe una ejecucion para esta semana")


        extracted = extract_location_telemetry_flow(week_start)

        metadata["records_extracted"] = len(
            extracted["events"]
        )
        metadata["source_hash"] = source_hash(extracted)

        result = transform_weekly_location_kpis_flow(
            extracted["events"],
            extracted["locations"],
            week_start,
        )

        metadata["records_processed"] = result[
            "records_processed"
        ]
        metadata["duplicate_count"] = result[
            "duplicate_count"
        ]
        metadata["rejected_count"] = len(result["errors"])
        metadata["errors"].extend(result["errors"])

        if result["errors"]:
            raise ValueError(
                "Datos incompletos: publicacion cancelada"
            )

        if len(result["rows"]) != 14:
            raise ValueError(
                "Catalogo de locales incompleto: "
                "se requieren los 14 locales"
            )

        # La exportacion es opcional: su fallo no detiene
        # la carga principal de los KPIs.
        snapshot_state = export_location_performance_flow(
            result["rows"],
            metadata["run_id"],
            return_state=True,
        )

        if snapshot_state.is_failed():
            warning = "Fallo en el snapshot opcional"
            logger.warning(warning)
            metadata["errors"].append(warning)

        metadata["rows_loaded"] = (
            load_weekly_location_performance_flow(
                result["rows"]
            )
        )

        metadata["status"] = "Completed"

    except Exception as exc:
        metadata["status"] = "Failed"
        metadata["errors"].append(
            f"Fallo del pipeline: {type(exc).__name__}"
        )
        logger.error(
            "El pipeline no pudo completar la ejecucion"
        )
        raise

    finally:
        if lock_connection is not None:
            try:
                if lock_acquired:
                    lock_connection.execute(
                        text("SELECT pg_advisory_unlock(:key)"),
                        {"key": lock_key},
                    )
            finally:
                lock_connection.close()

        metadata["finished_at"] = datetime.now(
            timezone.utc
        )

        audit_state = record_pipeline_run(
            metadata,
            return_state=True,
        )

        if audit_state.is_failed():
            output_dir = ROOT / "data" / "eval"
            output_dir.mkdir(parents=True, exist_ok=True)

            log_file = output_dir / "pipeline_runs.jsonl"

            with log_file.open("a", encoding="utf-8") as file:
                file.write(
                    json.dumps(metadata, default=str) + "\n"
                )

    return metadata


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Brasaland business performance pipeline"
    )

    parser.add_argument(
        "--week-start",
        type=date.fromisoformat,
        default=None,
    )

    args = parser.parse_args()

    weekly_location_performance_flow(
        week_start=args.week_start,
        trigger="cli",
    )

def get_latest_pipeline_run():
    query = text("""
        SELECT *
        FROM reporting.pipeline_runs
        ORDER BY started_at DESC, run_id DESC
        LIMIT 1
    """)

    with get_engine().connect() as connection:
        row = connection.execute(
            query
        ).mappings().first()

    return dict(row) if row else None


def get_weekly_location_performance(week_start=None):
    with get_engine().connect() as connection:
        if week_start is None:
            week_start = connection.execute(text("""
                SELECT MAX(week_start)
                FROM reporting.weekly_location_performance
            """)).scalar()

        if week_start is None:
            return {
                "week_start": None,
                "locations": [],
            }

        query = text("""
            SELECT
                location_id,
                country,
                total_purchase_cost,
                total_waste_cost,
                waste_ratio,
                stockout_events_count,
                price_alert_events_count,
                currency
            FROM reporting.weekly_location_performance
            WHERE week_start = :week_start
            ORDER BY country, location_id
        """)

        rows = connection.execute(
            query,
            {"week_start": week_start},
        ).mappings().all()

    return {
        "week_start": week_start,
        "locations": [dict(row) for row in rows],
    }
