"""
Brasaland Incident Report Analysis Module
Shared logic for CLI and API
"""

import csv
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, BinaryIO
from io import StringIO


@dataclass
class ValidationResult:
    """Holds validation results for analysis"""
    total_records: int = 0
    valid_records: int = 0
    invalid_records: int = 0

    # Invalid record breakdown
    missing_location_id: int = 0
    invalid_category: int = 0
    empty_description: int = 0
    missing_reporter_id: int = 0
    closed_no_score: int = 0
    invalid_score_range: int = 0

    # Category breakdown (valid records only)
    category_counts: Dict[str, int] = field(default_factory=lambda: {
        'CUSTOMER_COMPLAINT': 0,
        'EQUIPMENT': 0,
        'SUPPLY': 0,
        'FOOD_QUALITY': 0,
        'STAFF': 0
    })

    # Status breakdown (valid records only)
    status_counts: Dict[str, int] = field(default_factory=lambda: {
        'OPEN': 0,
        'CLOSED': 0,
        'DISCARDED': 0
    })

    # Satisfaction scores (closed records only)
    satisfaction_scores: List[int] = field(default_factory=list)

    # Score distribution
    score_distribution: Dict[int, int] = field(default_factory=lambda: {
        1: 0, 2: 0, 3: 0, 4: 0, 5: 0
    })


VALID_LOCATIONS = {f'COL-{i:02d}' for i in range(1, 11)} | {f'FLA-{i:02d}' for i in range(1, 5)}
VALID_CATEGORIES = {'CUSTOMER_COMPLAINT', 'EQUIPMENT', 'SUPPLY', 'FOOD_QUALITY', 'STAFF'}
VALID_STATUSES = {'OPEN', 'CLOSED', 'DISCARDED'}


def validate_incident_id(value: str) -> bool:
    """Validate incident_id format: BRS-XXXXXX"""
    if not value or len(value) != 10:
        return False
    return value.startswith('BRS-') and value[4:].isdigit()


def validate_date(value: str) -> bool:
    """Validate date format: YYYY-MM-DD"""
    if not value or len(value) != 10:
        return False
    parts = value.split('-')
    if len(parts) != 3:
        return False
    try:
        year, month, day = map(int, parts)
        return 1900 <= year <= 2100 and 1 <= month <= 12 and 1 <= day <= 31
    except ValueError:
        return False


def validate_location_id(value: str) -> bool:
    """Check if location_id is one of the 14 valid locations"""
    return value in VALID_LOCATIONS


def validate_category(value: str) -> bool:
    """Check if category is one of the 5 valid categories"""
    return value in VALID_CATEGORIES


def validate_description(value: str) -> bool:
    """Check if description has at least 5 characters"""
    return value and len(value) >= 5


def validate_reporter_id(value: str) -> bool:
    """Check if reporter_id is non-empty and format MGR-XX"""
    if not value or len(value) != 6:
        return False
    return value.startswith('MGR-') and value[4:].isdigit()


def validate_customer_id(value: str) -> bool:
    """Customer_id is optional, but if present must be format CLI-XXXXXX"""
    if not value:
        return True
    if len(value) != 10:
        return False
    return value.startswith('CLI-') and value[4:].isdigit()


def validate_satisfaction_score(value: str, status: str) -> Tuple[bool, bool]:
    """
    Validate satisfaction score.
    Returns (is_valid, is_required_missing)
    - is_required_missing: True if status=CLOSED but score is missing/invalid
    """
    if status == 'CLOSED':
        if not value:
            return False, True
        try:
            score = int(value)
            if not (1 <= score <= 5):
                return False, False
            return True, False
        except ValueError:
            return False, False
    return True, False


def validate_record(row: Dict[str, str]) -> Tuple[bool, List[str]]:
    """
    Validate a single record.
    Returns (is_valid, list_of_errors)
    """
    errors = []

    if not validate_location_id(row.get('location_id', '')):
        errors.append('missing_location_id')

    if not validate_category(row.get('category', '')):
        errors.append('invalid_category')

    if not validate_description(row.get('description', '')):
        errors.append('empty_description')

    if not validate_reporter_id(row.get('reporter_id', '')):
        errors.append('missing_reporter_id')

    status = row.get('status', '').strip()
    score_valid, required_missing = validate_satisfaction_score(
        row.get('satisfaction_score', '').strip(),
        status
    )

    if required_missing:
        errors.append('closed_no_score')
    elif not score_valid and row.get('satisfaction_score', '').strip():
        errors.append('invalid_score_range')

    return len(errors) == 0, errors


def analyze_csv_file(filepath: str) -> Tuple[ValidationResult, str]:
    """
    Read and analyze CSV file.
    Returns (ValidationResult, error_message)
    error_message is empty string if successful, otherwise contains error details
    """
    result = ValidationResult()

    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)

            if reader.fieldnames is None:
                return result, "Empty file or no header row"

            required_headers = {
                'incident_id', 'date', 'location_id', 'category',
                'description', 'status', 'reporter_id'
            }
            if not required_headers.issubset(set(reader.fieldnames or [])):
                return result, "CSV missing required headers"

            for row in reader:
                result.total_records += 1
                is_valid, errors = validate_record(row)

                if not is_valid:
                    result.invalid_records += 1
                    if 'missing_location_id' in errors:
                        result.missing_location_id += 1
                    if 'invalid_category' in errors:
                        result.invalid_category += 1
                    if 'empty_description' in errors:
                        result.empty_description += 1
                    if 'missing_reporter_id' in errors:
                        result.missing_reporter_id += 1
                    if 'closed_no_score' in errors:
                        result.closed_no_score += 1
                    if 'invalid_score_range' in errors:
                        result.invalid_score_range += 1
                else:
                    result.valid_records += 1

                    category = row.get('category', '').strip()
                    if category in result.category_counts:
                        result.category_counts[category] += 1

                    status = row.get('status', '').strip()
                    if status in result.status_counts:
                        result.status_counts[status] += 1

                    if status == 'CLOSED':
                        try:
                            score = int(row.get('satisfaction_score', '').strip())
                            if 1 <= score <= 5:
                                result.satisfaction_scores.append(score)
                                result.score_distribution[score] += 1
                        except (ValueError, AttributeError):
                            pass

    except FileNotFoundError:
        return result, f"File not found: {filepath}"
    except Exception as e:
        return result, f"Error reading file: {str(e)}"

    return result, ""


def analyze_csv_bytes(csv_content: bytes) -> Tuple[ValidationResult, str]:
    """
    Analyze CSV from bytes content.
    Returns (ValidationResult, error_message)
    error_message is empty string if successful
    """
    result = ValidationResult()

    try:
        # Decode bytes to string
        try:
            csv_text = csv_content.decode('utf-8')
        except UnicodeDecodeError:
            return result, "File is not valid UTF-8"

        # Read CSV from string
        f = StringIO(csv_text)
        reader = csv.DictReader(f)

        if reader.fieldnames is None:
            return result, "Empty file or no header row"

        required_headers = {
            'incident_id', 'date', 'location_id', 'category',
            'description', 'status', 'reporter_id'
        }
        if not required_headers.issubset(set(reader.fieldnames or [])):
            return result, "CSV missing required headers"

        for row in reader:
            result.total_records += 1
            is_valid, errors = validate_record(row)

            if not is_valid:
                result.invalid_records += 1
                if 'missing_location_id' in errors:
                    result.missing_location_id += 1
                if 'invalid_category' in errors:
                    result.invalid_category += 1
                if 'empty_description' in errors:
                    result.empty_description += 1
                if 'missing_reporter_id' in errors:
                    result.missing_reporter_id += 1
                if 'closed_no_score' in errors:
                    result.closed_no_score += 1
                if 'invalid_score_range' in errors:
                    result.invalid_score_range += 1
            else:
                result.valid_records += 1

                category = row.get('category', '').strip()
                if category in result.category_counts:
                    result.category_counts[category] += 1

                status = row.get('status', '').strip()
                if status in result.status_counts:
                    result.status_counts[status] += 1

                if status == 'CLOSED':
                    try:
                        score = int(row.get('satisfaction_score', '').strip())
                        if 1 <= score <= 5:
                            result.satisfaction_scores.append(score)
                            result.score_distribution[score] += 1
                    except (ValueError, AttributeError):
                        pass

    except Exception as e:
        return result, f"Error reading file: {str(e)}"

    return result, ""


def calculate_percentages(count: int, total: int) -> str:
    """Calculate and format percentage"""
    if total == 0:
        return "0.0%"
    return f"{(count / total) * 100:.1f}%"


def format_analysis_output(result: ValidationResult, filepath: str) -> str:
    """Format the analysis results as console output"""
    output = []
    output.append("=" * 60)
    output.append("  BRASALAND — INCIDENT REPORT ANALYSIS")
    output.append(f"  Source file: {filepath}")
    output.append("=" * 60)
    output.append("")

    output.append(f"TOTAL RECORDS IN FILE .......... {result.total_records}")
    output.append(f"  ├─ Valid records ................ {result.valid_records}")
    output.append(f"  └─ Invalid / incomplete .......... {result.invalid_records}")
    output.append("")

    if result.invalid_records > 0:
        output.append("INVALID RECORDS BREAKDOWN")
        output.append(f"  ├─ Missing location_id ........... {result.missing_location_id}")
        output.append(f"  ├─ Invalid or missing category ... {result.invalid_category}")
        output.append(f"  ├─ Empty description ............. {result.empty_description}")
        output.append(f"  ├─ Missing reporter_id ........... {result.missing_reporter_id}")
        output.append(f"  ├─ Closed case, no score ......... {result.closed_no_score}")
        output.append(f"  └─ Score out of range (1-5) ...... {result.invalid_score_range}")
        output.append("")

    if result.valid_records > 0:
        output.append("BREAKDOWN BY CATEGORY (valid records)")
        categories = sorted(result.category_counts.items())
        for idx, (category, count) in enumerate(categories):
            percentage = calculate_percentages(count, result.valid_records)
            is_last = idx == len(categories) - 1
            prefix = "└─" if is_last else "├─"
            output.append(f"  {prefix} {category:<25} {count:>3}  ({percentage})")
        output.append("")

    if result.valid_records > 0:
        output.append("BREAKDOWN BY STATUS (valid records)")
        statuses = ['OPEN', 'CLOSED', 'DISCARDED']
        for idx, status in enumerate(statuses):
            count = result.status_counts[status]
            percentage = calculate_percentages(count, result.valid_records)
            is_last = idx == len(statuses) - 1
            prefix = "└─" if is_last else "├─"
            output.append(f"  {prefix} {status:<25} {count:>3}  ({percentage})")
        output.append("")

    closed_count = result.status_counts['CLOSED']
    output.append("SATISFACTION INDEX (closed cases)")
    output.append(f"  Scored cases: {len(result.satisfaction_scores)} of {closed_count}")

    if result.satisfaction_scores:
        avg_score = sum(result.satisfaction_scores) / len(result.satisfaction_scores)
        output.append(f"  Average score: {avg_score:.2f} / 5.00")

    score_labels = {
        1: "Very dissatisfied",
        2: "Dissatisfied",
        3: "Neutral",
        4: "Satisfied",
        5: "Very satisfied"
    }

    for idx, score in enumerate([1, 2, 3, 4, 5]):
        count = result.score_distribution[score]
        is_last = idx == 4
        prefix = "└─" if is_last else "├─"
        output.append(f"  {prefix} Score {score} ({score_labels[score]:<20}) ... {count}")

    output.append("")
    output.append("=" * 60)

    return "\n".join(output)


def result_to_csv_rows(result: ValidationResult) -> List[List[str]]:
    """Convert analysis result to CSV rows (metric, value, percentage)"""
    rows = [['metric', 'value', 'percentage']]

    rows.append(['Total records', str(result.total_records), ''])
    rows.append(['Valid records', str(result.valid_records), ''])
    rows.append(['Invalid records', str(result.invalid_records), ''])
    rows.append([''])

    rows.append(['Invalid - Missing location_id', str(result.missing_location_id), ''])
    rows.append(['Invalid - Invalid/missing category', str(result.invalid_category), ''])
    rows.append(['Invalid - Empty description', str(result.empty_description), ''])
    rows.append(['Invalid - Missing reporter_id', str(result.missing_reporter_id), ''])
    rows.append(['Invalid - Closed case, no score', str(result.closed_no_score), ''])
    rows.append(['Invalid - Score out of range', str(result.invalid_score_range), ''])
    rows.append([''])

    for category, count in sorted(result.category_counts.items()):
        percentage = calculate_percentages(count, result.valid_records)
        rows.append([f'Category - {category}', str(count), percentage])
    rows.append([''])

    for status in ['OPEN', 'CLOSED', 'DISCARDED']:
        count = result.status_counts[status]
        percentage = calculate_percentages(count, result.valid_records)
        rows.append([f'Status - {status}', str(count), percentage])
    rows.append([''])

    rows.append(['Closed cases with scores', str(len(result.satisfaction_scores)), ''])
    if result.satisfaction_scores:
        avg_score = sum(result.satisfaction_scores) / len(result.satisfaction_scores)
        rows.append(['Average satisfaction score', f'{avg_score:.2f}', ''])

    for score in [1, 2, 3, 4, 5]:
        count = result.score_distribution[score]
        rows.append([f'Satisfaction score {score}', str(count), ''])

    return rows
