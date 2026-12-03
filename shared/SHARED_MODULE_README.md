# Shared Brasaland Analysis Module
## Reusable Logic for CLI and API

The shared analysis module (`shared/brasaland_analysis.py`) contains all core validation and analysis logic used by both the CLI script and the FastAPI backend.

### Design Principles

1. **Single Source of Truth** - Validation logic defined once, used everywhere
2. **No Duplication** - CLI and API use identical functions
3. **Stateless** - Functions don't modify module-level state (except dataclass construction)
4. **Testable** - All functions tested independently
5. **Reusable** - Functions designed for different input formats (file, bytes, dict)

### Core Functions

#### Validation Functions

**Individual Field Validators:**

```python
validate_incident_id(value: str) -> bool
validate_date(value: str) -> bool
validate_location_id(value: str) -> bool
validate_category(value: str) -> bool
validate_description(value: str) -> bool
validate_reporter_id(value: str) -> bool
validate_customer_id(value: str) -> bool
validate_satisfaction_score(value: str, status: str) -> Tuple[bool, bool]
```

Each validator:
- Returns boolean for simple fields (incident_id, date, etc.)
- Returns (is_valid, is_required_missing) for satisfaction_score
- Uses efficient algorithms (sets for lookup tables, regex for format)

**Record-Level Validation:**

```python
validate_record(row: Dict[str, str]) -> Tuple[bool, List[str]]
```

Validates complete record against all rules, returning:
- `is_valid` - True if record passes all validations
- `errors` - List of error types (if any)

#### Analysis Functions

**File-Based Analysis:**

```python
analyze_csv_file(filepath: str) -> Tuple[ValidationResult, str]
```

- Reads CSV from disk
- Returns (result, error_message)
- Handles FileNotFoundError and other I/O errors

**Bytes-Based Analysis:**

```python
analyze_csv_bytes(csv_content: bytes) -> Tuple[ValidationResult, str]
```

- Analyzes CSV from bytes (used by API)
- Handles UTF-8 decoding errors
- Returns (result, error_message)

#### Export Functions

**CSV Row Generation:**

```python
result_to_csv_rows(result: ValidationResult) -> List[List[str]]
```

Generates CSV rows with:
- Header: `metric`, `value`, `percentage`
- Sections: totals, invalid breakdown, categories, statuses, satisfaction scores
- One row per metric for easy spreadsheet integration

**Console Output Formatting:**

```python
format_analysis_output(result: ValidationResult, filepath: str) -> str
```

Generates formatted console output matching the briefing specification exactly.

**Percentage Calculation:**

```python
calculate_percentages(count: int, total: int) -> str
```

Formats percentages as "XX.X%" with safe handling of division by zero.

### Data Structure

**ValidationResult Dataclass:**

```python
@dataclass
class ValidationResult:
    # Counts
    total_records: int
    valid_records: int
    invalid_records: int

    # Invalid record breakdown
    missing_location_id: int
    invalid_category: int
    empty_description: int
    missing_reporter_id: int
    closed_no_score: int
    invalid_score_range: int

    # Category breakdown (5 categories)
    category_counts: Dict[str, int]

    # Status breakdown (3 statuses)
    status_counts: Dict[str, int]

    # Satisfaction scores (CLOSED records only)
    satisfaction_scores: List[int]  # Actual scores
    score_distribution: Dict[int, int]  # 1-5 score counts
```

### Constants

```python
VALID_LOCATIONS  # Set of 14 valid location codes
VALID_CATEGORIES # Set of 5 valid categories
VALID_STATUSES   # Set of 3 valid status values
```

### Usage Examples

#### CLI Script

```python
from shared.brasaland_analysis import (
    analyze_csv_file,
    format_analysis_output,
    result_to_csv_rows
)

# Analyze file
result, error = analyze_csv_file('incidents.csv')

if error and result.total_records == 0:
    print(f"Error: {error}")
else:
    # Display results
    output = format_analysis_output(result, 'incidents.csv')
    print(output)

    # Export to CSV
    rows = result_to_csv_rows(result)
    with open('results.csv', 'w') as f:
        writer = csv.writer(f)
        writer.writerows(rows)
```

#### API Backend

```python
from shared.brasaland_analysis import (
    analyze_csv_bytes,
    result_to_csv_rows
)

# In route handler
csv_content = await file.read()
result, error = analyze_csv_bytes(csv_content)

if error:
    raise HTTPException(status_code=400, detail=error)

# Convert to JSON response
response = validation_result_to_response(result)
return response
```

#### Custom Analysis

```python
from shared.brasaland_analysis import validate_record, ValidationResult

# Validate individual records
records = [
    {'incident_id': 'BRS-000001', 'date': '2024-01-01', ...},
    {'incident_id': 'BRS-000002', 'date': '2024-01-01', ...},
]

for record in records:
    is_valid, errors = validate_record(record)
    if not is_valid:
        print(f"Record {record['incident_id']} has errors: {errors}")
```

### Testing Strategy

The module is tested with:

**30 CLI Tests:**
- 17 tests for individual validation functions
- 4 tests for record-level validation
- 6 tests for CSV file analysis
- 1 test for bytes analysis
- 2 tests for export functionality

**13 API Tests:**
- Uses the same validation logic indirectly
- Tests integration with FastAPI layer

**All tests use fictional data only** - no customer incident data is accessed or retained.

### Error Handling

The module handles errors gracefully:

1. **File I/O Errors:**
   - FileNotFoundError → error message returned
   - Other exceptions → caught and reported

2. **CSV Parsing Errors:**
   - Missing headers → error message
   - Malformed rows → skipped or reported
   - Invalid field values → counted in validation

3. **Data Type Errors:**
   - ValueError during int() conversion → handled
   - AttributeError on string operations → handled

4. **Edge Cases:**
   - Empty files → returns ValidationResult with 0 records
   - Division by zero in percentage calculation → returns "0.0%"
   - Missing optional fields → treated as valid if not required

### Performance Characteristics

- **Time Complexity:** O(n) for n records (single pass through CSV)
- **Space Complexity:** O(n) for storing satisfaction scores
- **Validation:** O(1) using set lookups for locations/categories
- **Parsing:** Streaming CSV reader (not loading entire file)

### Integration Points

The module is designed for integration with:

1. **CLI Script** (`scripts/analyze.py`)
   - File-based analysis
   - Console output formatting
   - CSV export

2. **FastAPI Backend** (`services/api/main.py`)
   - Bytes-based analysis (from uploaded files)
   - JSON response conversion
   - CSV export via streaming response

3. **Future Database** (Phase 2B)
   - ValidationResult can be serialized to DB
   - Analysis history tracking
   - Trend analysis

### Validation Rules Reference

| Rule | Function | Check |
|------|----------|-------|
| 1 | `validate_location_id()` | Must be one of 14 valid locations |
| 2 | `validate_category()` | Must be one of 5 valid categories |
| 3 | `validate_description()` | Minimum 5 characters |
| 4 | `validate_reporter_id()` | Format MGR-XX |
| 5 | Conditional in `validate_record()` | CLOSED requires satisfaction_score |
| 6 | `validate_satisfaction_score()` | Score must be 1-5 |

### Future Enhancements

**Analysis Enhancements:**
- Trend analysis (compare results over time)
- Anomaly detection (identify unusual patterns)
- Predictive analysis (forecast incident rates)

**Performance Optimizations:**
- Caching of validation sets
- Parallel processing for large files
- Database query optimization (Phase 2B+)

**Extended Features:**
- Custom rule definitions
- Flexible output formats (JSON, XML, PDF)
- Real-time streaming analysis

### Maintenance Notes

- All validation constants defined at module level for easy updates
- Error messages are user-friendly and actionable
- Comments explain non-obvious logic
- Type hints for IDE support and documentation
- Docstrings for all public functions

### License

Internal - Brasaland Digital Team
