"""Per-record validation against HealthCore BRIEFING rules.

Every function returns a list of ``InvalidReason`` values.
An empty list means the record is valid.
Patient IDs are never included in error output (PHI compliance).
"""

from __future__ import annotations

import re

from packages.shared.models import (
    DESCRIPTION_MIN_LENGTH,
    SCORE_MAX,
    SCORE_MIN,
    VALID_CATEGORIES,
    VALID_CLINICS,
    VALID_STATUSES,
    _DATE_RE,
    IncidentRecord,
    InvalidReason,
)

_PATIENT_ID_RE = re.compile(r"^PAT-\d{6}$")


def validate_record(record: IncidentRecord) -> list[InvalidReason]:
    """Validate a single incident record against all BRIEFING rules.

    Returns a list of ``InvalidReason`` values (empty = valid).
    """
    errors: list[InvalidReason] = []

    # 1. Missing or invalid clinic_id
    if not record.clinic_id or record.clinic_id not in VALID_CLINICS:
        errors.append(InvalidReason.INVALID_CLINIC)

    # 2. Country/clinic mismatch
    if record.clinic_id and record.clinic_id in VALID_CLINICS:
        expected_country = VALID_CLINICS[record.clinic_id]
        if record.country != expected_country:
            errors.append(InvalidReason.COUNTRY_MISMATCH)

    # 3. Missing or invalid category
    if not record.category or record.category not in VALID_CATEGORIES:
        errors.append(InvalidReason.INVALID_CATEGORY)

    # 4. Invalid date
    if not record.date or not _DATE_RE.match(record.date):
        errors.append(InvalidReason.INVALID_DATE)

    # 5. Empty description
    desc = record.description or ""
    if len(desc.strip()) < DESCRIPTION_MIN_LENGTH:
        errors.append(InvalidReason.EMPTY_DESCRIPTION)

    # 6. Missing patient_id
    if not record.patient_id or not _PATIENT_ID_RE.match(record.patient_id):
        errors.append(InvalidReason.MISSING_PATIENT_ID)

    # 7. Closed case without satisfaction score
    status_upper = record.status.upper() if record.status else ""
    if status_upper == "CLOSED":
        score_raw = (record.satisfaction_score or "").strip()
        if not score_raw:
            errors.append(InvalidReason.CLOSED_NO_SCORE)
        else:
            try:
                score = int(score_raw)
                if score < SCORE_MIN or score > SCORE_MAX:
                    errors.append(InvalidReason.SCORE_OUT_OF_RANGE)
            except (ValueError, TypeError):
                errors.append(InvalidReason.SCORE_OUT_OF_RANGE)

    # Also check score out of range regardless of status (if value present)
    score_raw = (record.satisfaction_score or "").strip()
    if score_raw and InvalidReason.CLOSED_NO_SCORE not in errors:
        try:
            score = int(score_raw)
            if score < SCORE_MIN or score > SCORE_MAX:
                if InvalidReason.SCORE_OUT_OF_RANGE not in errors:
                    errors.append(InvalidReason.SCORE_OUT_OF_RANGE)
        except (ValueError, TypeError):
            if InvalidReason.SCORE_OUT_OF_RANGE not in errors:
                errors.append(InvalidReason.SCORE_OUT_OF_RANGE)

    return errors
