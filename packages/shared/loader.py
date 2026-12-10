"""CSV loading utilities for incident data."""

from __future__ import annotations

import csv
import io

from packages.shared.models import IncidentRecord


def load_records_from_file(path: str) -> list[IncidentRecord]:
    """Load incident records from a CSV file path."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return _parse_csv(f.read())
    except FileNotFoundError:
        raise
    except PermissionError:
        raise
    except (OSError, csv.Error) as exc:
        raise RuntimeError(f"Failed to read or parse CSV file at {path}: {exc}") from exc


def load_records_from_text(text: str) -> list[IncidentRecord]:
    """Load incident records from a raw CSV string."""
    return _parse_csv(text)


def _parse_csv(content: str) -> list[IncidentRecord]:
    """Parse CSV content into IncidentRecord objects.

    Handles quoted fields correctly via csv.DictReader.
    """
    try:
        reader = csv.DictReader(io.StringIO(content))
        records: list[IncidentRecord] = []
        for row in reader:
            record = IncidentRecord(
                incident_id=row.get("incident_id", "").strip(),
                date=row.get("date", "").strip(),
                clinic_id=row.get("clinic_id", "").strip(),
                country=row.get("country", "").strip(),
                category=row.get("category", "").strip(),
                description=row.get("description", "").strip(),
                status=row.get("status", "").strip(),
                patient_id=row.get("patient_id", "").strip(),
                satisfaction_score=row.get(
                    "satisfaction_score", "").strip() or None,
            )
            records.append(record)
        return records
    except csv.Error as exc:
        raise RuntimeError(f"CSV parsing failed: {exc}") from exc
