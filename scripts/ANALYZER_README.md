# Brasaland Incident Report Analyzer
## Phase 1 Implementation

A Python-based CSV analysis utility for validating and analyzing Brasaland restaurant incident reports.

### Overview

The Incident Report Analyzer processes CSV files containing operational incident data from Brasaland's 14 restaurant locations. It validates records against strict business rules, counts invalid records with detailed error classification, and generates statistical summaries suitable for operations management.

### Features

- **CSV Validation**: Validates all required fields against explicit business rules
- **Error Tracking**: Reports each validation failure type with counts
- **Statistical Analysis**: Generates category, status, and satisfaction score distributions
- **Console Output**: Clean, readable summary formatted for terminal display
- **CSV Export**: Exports results as `results.csv` for spreadsheet integration
- **Reusable Functions**: Organized with separate validation and analysis functions for backend API integration
- **Error Handling**: Graceful handling of missing files, empty data, malformed CSV, and edge cases

### Installation & Usage

#### Basic Usage

```bash
python analyze.py <path-to-csv-file>
```

**Example:**
```bash
python analyze.py incidents.csv
```

#### Requirements

- Python 3.6+
- No external dependencies (uses only Python standard library)

### CSV File Format

**Expected columns:**
- `incident_id` - Unique ID (format: `BRS-XXXXXX`)
- `date` - Date string (format: `YYYY-MM-DD`)
- `location_id` - Location code (COL-01 to COL-10, FLA-01 to FLA-04)
- `category` - One of: CUSTOMER_COMPLAINT, EQUIPMENT, SUPPLY, FOOD_QUALITY, STAFF
- `description` - Free text, minimum 5 characters
- `status` - One of: OPEN, CLOSED, DISCARDED
- `customer_id` - Optional (format: `CLI-XXXXXX`)
- `satisfaction_score` - Integer 1-5 (required if status=CLOSED)
- `reporter_id` - Manager ID (format: `MGR-XX`)

### Validation Rules

A record is marked **invalid** if any of these conditions are true:

1. **Missing `location_id`** - Field empty or not in valid location list
2. **Missing or invalid `category`** - Field empty or not one of 5 categories
3. **Empty `description`** - Field empty or fewer than 5 characters
4. **Missing `reporter_id`** - Field empty or invalid format
5. **CLOSED without score** - Status is CLOSED but satisfaction_score missing
6. **Score out of range** - Satisfaction score present but not in 1-5

Each invalid record is counted once, even if it has multiple errors.

### Output

The script produces:

1. **Console Summary** - Formatted table showing:
   - Total, valid, and invalid record counts
   - Invalid records breakdown by rule type
   - Category distribution with percentages
   - Status distribution with percentages
   - Satisfaction score analysis (average + distribution)

2. **CSV Export** (optional) - `results.csv` file with:
   - One row per metric
   - Columns: `metric`, `value`, `percentage`

### Module Structure

The implementation is organized into reusable functions for backend API integration:

#### Validation Functions
- `validate_incident_id(value)` - Check ID format
- `validate_date(value)` - Check date format
- `validate_location_id(value)` - Check against valid locations
- `validate_category(value)` - Check against valid categories
- `validate_description(value)` - Check length requirement
- `validate_reporter_id(value)` - Check reporter ID format
- `validate_customer_id(value)` - Check optional customer ID
- `validate_satisfaction_score(value, status)` - Check score validity and requirement

#### Analysis Functions
- `validate_record(row)` - Validate complete record, return (is_valid, errors_list)
- `analyze_csv(filepath)` - Analyze entire CSV file, return ValidationResult
- `format_analysis_output(result, filepath)` - Format results for console display
- `export_to_csv(result, filepath)` - Export results to CSV file

#### Data Classes
- `ValidationResult` - Dataclass holding all analysis results with fields for:
  - Record counts (total, valid, invalid)
  - Error breakdown
  - Category and status counts
  - Satisfaction score data

### Error Handling

The script gracefully handles:
- **Missing files** - Reports error and exits cleanly
- **Empty CSV files** - Reports zero records
- **Missing headers** - Validates required columns are present
- **Malformed CSV** - Attempts to read with standard csv library error handling
- **Division by zero** - Uses safe percentage calculations with zero checks
- **Invalid UTF-8** - Specifies UTF-8 encoding explicitly

### Testing

Comprehensive automated tests are included in `test_analyze.py`:

```bash
python test_analyze.py
```

**Test Coverage:**
- Individual validation functions (17 tests)
- Complete record validation (4 tests)
- CSV analysis workflows (8 tests)
- CSV export functionality (1 test)
- Edge cases and boundaries (2 tests)

**Total: 31 tests** using fictional data only

#### Running Tests
```bash
# Run all tests
python test_analyze.py

# Or using unittest directly
python -m unittest test_analyze -v
```

All tests pass without accessing or displaying any customer incident data.

### Performance Considerations

- **Streaming Processing**: The CSV is read line-by-line, suitable for large files
- **Memory Efficient**: Satisfaction scores are stored in a list but only for CLOSED records
- **No External APIs**: Uses only Python built-in libraries, no network calls
- **Fast Validation**: O(1) lookups for location/category validation using sets

### Design Notes

The implementation follows these principles:

1. **Separation of Concerns** - Validation functions separate from analysis logic
2. **Reusability** - Functions designed for backend API integration
3. **Clarity** - Single-responsibility functions with clear naming
4. **Safety** - Explicit error handling at each step
5. **Testability** - All public functions tested with fictional data

### Backend Integration

The validation and analysis functions are designed to be reused by the Phase 2 backend API:

```python
from analyze import ValidationResult, validate_record, analyze_csv

# Option 1: Analyze complete file
result = analyze_csv(filepath)

# Option 2: Validate individual records (for API endpoints)
row_data = {...}
is_valid, errors = validate_record(row_data)

# Access results
if result.valid_records > 0:
    avg_score = sum(result.satisfaction_scores) / len(result.satisfaction_scores)
    category_distribution = result.category_counts
```

### Limitations & Future Work

**Current Phase 1 Limitations:**
- Command-line interface only (no web UI)
- Batch processing only (no real-time streaming)
- No database integration
- No authentication or authorization

**Future Phases:**
- Phase 2: Backend REST API with database integration
- Phase 3: Web dashboard and real-time monitoring
- Phase 4: Advanced analytics and reporting

### License

Internal - Brasaland Digital Team
