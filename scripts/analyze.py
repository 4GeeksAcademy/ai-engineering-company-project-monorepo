#!/usr/bin/env python3
"""
HealthCore — Patient Incident Report Analysis (CLI)

Usage:
    python scripts/analyze.py data/raw/incidents-healthcore.csv

Reads a CSV of patient incident records, validates each row against HealthCore
BRIEFING rules, computes summary metrics, and prints a formatted report.

Protected Health Information (PHI) — patient_id values are NEVER printed,
logged, or exported.
"""

from __future__ import annotations
from packages.shared.loader import load_records_from_file
from packages.shared.metrics import compute_metrics, percent_str
from packages.shared.validator import validate_record
from packages.shared.models import SCORE_LABELS, ValidationError

import argparse
import csv
import sys
from pathlib import Path

# Ensure we can import from packages/
_REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_REPO_ROOT))


# ── Formatter ───────────────────────────────────────────────

SEP = "=" * 60


def print_header(path: str) -> None:
    print()
    print(SEP)
    print("  HEALTHCORE — PATIENT INCIDENT REPORT ANALYSIS")
    print(f"  Source file: {path}")
    print(SEP)
    print()


def print_totals(total: int, valid: int, invalid: int) -> None:
    print("TOTAL RECORDS IN FILE ..........", total)
    print(f"  ├─ Valid records ................ {valid}")
    print(f"  └─ Invalid / incomplete .......... {invalid}")
    print()


def print_invalid_breakdown(breakdown: dict[str, int]) -> None:
    print("INVALID RECORDS BREAKDOWN")
    rules_in_order = [
        "Invalid or missing clinic_id",
        "Country/clinic mismatch",
        "Invalid or missing category",
        "Invalid date format",
        "Empty description",
        "Missing patient_id",
        "Closed case, no score",
    ]
    for rule in rules_in_order:
        count = breakdown.get(rule, 0)
        dots = "." * (35 - len(rule))
        print(f"  ├─ {rule} {dots} {count}")
    print()


def print_category_breakdown(breakdown: dict[str, int], total: int) -> None:
    print("BREAKDOWN BY CATEGORY (valid records)")
    order = ["APPOINTMENT", "BILLING", "CLINICAL_CARE",
             "ACCESSIBILITY", "ADMINISTRATIVE"]
    for cat in order:
        count = breakdown.get(cat, 0)
        pct = percent_str(count, total)
        dots = "." * (34 - len(cat))
        print(f"  ├─ {cat} {dots} {count}  ({pct})")
    print()


def print_status_breakdown(breakdown: dict[str, int], total: int) -> None:
    print("BREAKDOWN BY STATUS (valid records)")
    order = ["OPEN", "CLOSED", "DISCARDED"]
    for st in order:
        count = breakdown.get(st, 0)
        pct = percent_str(count, total)
        dots = "." * (38 - len(st))
        print(f"  ├─ {st} {dots} {count}  ({pct})")
    print()


def print_country_breakdown(breakdown: dict[str, int], total: int) -> None:
    print("BREAKDOWN BY COUNTRY (valid records) — recommended, not required")
    order = ["US", "UK"]
    for co in order:
        count = breakdown.get(co, 0)
        pct = percent_str(count, total)
        dots = "." * (40 - len(co))
        print(f"  ├─ {co} {dots} {count}  ({pct})")
    print()


def print_satisfaction(sat) -> None:
    print("SATISFACTION INDEX (closed cases)")
    print(f"  Scored cases: {sat.scored_count} of {sat.total_closed}")
    print(f"  Average score: {sat.average_score:.2f} / 5.00")
    for score in range(1, 6):
        count = sat.score_distribution.get(score, 0)
        label = SCORE_LABELS.get(score, "")
        dots = "." * (25 - len(f"Score {score} ({label})"))
        print(f"  ├─ Score {score} ({label}) {dots} {count}")
    print()


# ── CSV Export ──────────────────────────────────────────────


def build_export_rows(metrics) -> list[list[str]]:
    """Build rows for the export CSV: [metric, value, percentage]."""
    rows: list[list[str]] = [
        ["total_records", str(metrics.total_processed), ""],
        ["valid_records", str(metrics.valid_count), ""],
        ["invalid_records", str(metrics.invalid_count), ""],
    ]

    # Invalid breakdown
    for rule, count in sorted(metrics.invalid_breakdown.items()):
        safe = rule.lower().replace(" ", "_").replace("/", "_").replace(",", "")
        rows.append([f"invalid_{safe}", str(count), ""])

    # Category
    for cat in ["APPOINTMENT", "BILLING", "CLINICAL_CARE", "ACCESSIBILITY", "ADMINISTRATIVE"]:
        count = metrics.category_breakdown.get(cat, 0)
        pct = percent_str(
            count, metrics.valid_count) if metrics.valid_count else "0.0%"
        rows.append([f"category_{cat}", str(count), pct])

    # Status
    for st in ["OPEN", "CLOSED", "DISCARDED"]:
        count = metrics.status_breakdown.get(st, 0)
        pct = percent_str(
            count, metrics.valid_count) if metrics.valid_count else "0.0%"
        rows.append([f"status_{st}", str(count), pct])

    # Country
    for co in ["US", "UK"]:
        count = metrics.country_breakdown.get(co, 0)
        pct = percent_str(
            count, metrics.valid_count) if metrics.valid_count else "0.0%"
        rows.append([f"country_{co}", str(count), pct])

    # Satisfaction
    sat = metrics.satisfaction
    if sat:
        rows.append(["satisfaction_scored", str(sat.scored_count), ""])
        rows.append(["satisfaction_total_closed", str(sat.total_closed), ""])
        rows.append(["satisfaction_average", f"{sat.average_score:.2f}", ""])
        for score in range(1, 6):
            count = sat.score_distribution.get(score, 0)
            rows.append([f"satisfaction_score_{score}", str(count), ""])

    return rows


def export_csv(rows: list[list[str]], path: str = "results.csv") -> None:
    """Write export rows to a CSV file."""
    try:
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["metric", "value", "percentage"])
            writer.writerows(rows)
        print(f"Results exported to {path}")
    except OSError as exc:
        print(f"Error: could not write to '{path}': {exc}", file=sys.stderr)
        raise


def prompt_export(rows: list[list[str]]) -> None:
    """Ask user whether to export results to CSV."""
    try:
        answer = input("Export results to CSV? [y / n]: ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        answer = "n"
    if answer == "y":
        export_csv(rows)


# ── Main ────────────────────────────────────────────────────


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="HealthCore — Patient Incident Report Analysis"
    )
    parser.add_argument(
        "csv_path",
        type=str,
        help="Path to the incidents CSV file",
    )
    parser.add_argument(
        "--export",
        nargs="?",
        const="results.csv",
        default=None,
        metavar="PATH",
        help="Export results to CSV (default: results.csv)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    csv_path = args.csv_path

    # Load
    try:
        records = load_records_from_file(csv_path)
    except (FileNotFoundError, PermissionError) as exc:
        print(f"Error: cannot read file '{csv_path}': {exc}", file=sys.stderr)
        return 1
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    # Validate
    errors_map: dict[str, list] = {}
    for rec in records:
        errs = validate_record(rec)
        if errs:
            errors_map[rec.incident_id] = errs

    # Build validation error list (first error per invalid record)
    validation_errors: list[ValidationError] = []
    for rec in records:
        errs = errors_map.get(rec.incident_id, [])
        if errs:
            validation_errors.append(ValidationError(
                incident_id=rec.incident_id, reason=errs[0]))

    # Metrics
    metrics = compute_metrics(records, validation_errors)

    # ── Print report ──
    print_header(csv_path)
    print_totals(metrics.total_processed,
                 metrics.valid_count, metrics.invalid_count)
    print_invalid_breakdown(metrics.invalid_breakdown)
    print_category_breakdown(metrics.category_breakdown, metrics.valid_count)
    print_status_breakdown(metrics.status_breakdown, metrics.valid_count)
    print_country_breakdown(metrics.country_breakdown, metrics.valid_count)
    print_satisfaction(metrics.satisfaction)
    print(SEP)
    print()

    # Export
    export_rows = build_export_rows(metrics)
    if args.export:
        export_csv(export_rows, path=args.export)
    else:
        prompt_export(export_rows)

    return 0


if __name__ == "__main__":
    sys.exit(main())
