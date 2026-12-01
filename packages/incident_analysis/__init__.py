"""TrackFlow CSV validation, aggregation, and report export."""

import csv
import re
from collections import Counter
from datetime import date
from typing import TextIO

FIELDS = (
    "incident_id", "date", "country", "customer_type", "tracking_number",
    "carrier", "category", "description", "status", "customer_email",
    "satisfaction_score",
)
CARRIERS = {
    "US": {"UPS", "FEDEX", "DHL_US"},
    "ES": {"MRW", "SEUR", "DHL_ES", "LOCAL_ES"},
}
ALL_CARRIERS = set().union(*CARRIERS.values())
CATEGORIES = ("LOST_PARCEL", "DELAYED_DELIVERY", "WRONG_ADDRESS", "RETURN_REQUEST", "DAMAGE")
STATUSES = ("OPEN", "CLOSED", "DISCARDED")
SCORES = ("1", "2", "3", "4", "5")
ISSUES = {
    "row_width": "Incorrect number of fields",
    "incident_id": "Invalid or missing incident ID",
    "duplicate_incident_id": "Duplicate incident ID",
    "date": "Invalid or missing date",
    "country": "Invalid or missing country",
    "customer_type": "Invalid or missing customer type",
    "tracking_number": "Invalid tracking number",
    "carrier": "Invalid or missing carrier",
    "carrier_country": "Carrier/country mismatch",
    "category": "Invalid or missing category",
    "description": "Invalid or missing description",
    "status": "Invalid or missing status",
    "customer_email": "Invalid or missing email",
    "closed_without_score": "Closed incident, no score",
    "satisfaction_score": "Score must be an integer from 1 to 5",
}


class CsvInputError(ValueError):
    """An input error whose message contains no source data."""


def is_valid_date(value):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def invalid_reasons(row, seen_ids):
    reasons = []
    if len(row) != len(FIELDS):
        reasons.append("row_width")
    cells = [value.strip() for value in row[:len(FIELDS)]]
    cells.extend([""] * (len(FIELDS) - len(cells)))
    incident_id, day, country, customer_type, tracking, carrier, category, description, status, email, score = cells

    if not re.fullmatch(r"TRF-[0-9]{6}", incident_id):
        reasons.append("incident_id")
    else:
        number = int(incident_id[4:])
        if seen_ids[number]:
            reasons.append("duplicate_incident_id")
        seen_ids[number] = 1
    if not is_valid_date(day):
        reasons.append("date")
    if country not in CARRIERS:
        reasons.append("country")
    if customer_type not in {"B2B", "B2C"}:
        reasons.append("customer_type")
    if len(tracking) < 8:
        reasons.append("tracking_number")
    if carrier not in ALL_CARRIERS:
        reasons.append("carrier")
    elif country in CARRIERS and carrier not in CARRIERS[country]:
        reasons.append("carrier_country")
    if category not in CATEGORIES:
        reasons.append("category")
    if len(description) < 5:
        reasons.append("description")
    if status not in STATUSES:
        reasons.append("status")
    if "@" not in email:
        reasons.append("customer_email")
    if status == "CLOSED" and not score:
        reasons.append("closed_without_score")
    if score and score not in SCORES:
        reasons.append("satisfaction_score")

    return reasons, category, status, country, score


def analyze(stream: TextIO) -> dict:
    """Aggregate a CSV in one pass, with bounded storage for the six-digit ID space."""
    try:
        return _read_records(stream)
    except UnicodeDecodeError:
        raise CsvInputError("The CSV must use UTF-8 encoding.") from None
    except csv.Error:
        raise CsvInputError("The file contains malformed CSV data.") from None


def _read_records(stream):
    reader = csv.reader(stream, strict=True)
    header = next(reader, [])
    if not header:
        raise CsvInputError("The CSV file is empty.")
    if tuple(header) != FIELDS:
        raise CsvInputError("The CSV header must match the TrackFlow field names and order.")

    seen_ids = bytearray(1_000_000)
    category_counts = Counter(dict.fromkeys(CATEGORIES, 0))
    status_counts = Counter(dict.fromkeys(STATUSES, 0))
    country_counts = Counter(dict.fromkeys(CARRIERS, 0))
    score_counts = Counter(dict.fromkeys(SCORES, 0))
    reasons = Counter()
    total = invalid = 0

    for row in reader:
        if not row:
            continue
        total += 1
        row_reasons, category, status, country, score = invalid_reasons(row, seen_ids)
        if row_reasons:
            invalid += 1
            reasons.update(row_reasons)
            continue
        category_counts[category] += 1
        status_counts[status] += 1
        country_counts[country] += 1
        if status == "CLOSED":
            score_counts[score] += 1

    if not total:
        raise CsvInputError("The CSV has a header but contains no incident records.")

    scored = sum(score_counts.values())
    weighted_score = sum(int(score) * count for score, count in score_counts.items())
    return {
        "total": total,
        "valid": total - invalid,
        "invalid": invalid,
        "invalid_reasons": [
            {"code": code, "label": label, "count": reasons[code]}
            for code, label in ISSUES.items() if reasons[code]
        ],
        "categories": dict(category_counts),
        "statuses": dict(status_counts),
        "countries": dict(country_counts),
        "satisfaction": {
            "scored": scored,
            "average": round(weighted_score / scored, 2) if scored else None,
            "scores": dict(score_counts),
        },
    }


def write_csv(stream: TextIO, summary: dict) -> None:
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(("section", "metric", "value"))
    for metric in ("total", "valid", "invalid"):
        writer.writerow(("totals", metric, summary[metric]))
    for issue in summary["invalid_reasons"]:
        writer.writerow(("invalid_reasons", issue["code"], issue["count"]))
    for section in ("categories", "statuses", "countries"):
        for name, count in summary[section].items():
            writer.writerow((section, name, count))
    satisfaction = summary["satisfaction"]
    average = satisfaction["average"]
    writer.writerow(("satisfaction", "scored", satisfaction["scored"]))
    writer.writerow(("satisfaction", "average", f"{average:.2f}" if average is not None else ""))
    for score, count in satisfaction["scores"].items():
        writer.writerow(("satisfaction", f"score_{score}", count))
