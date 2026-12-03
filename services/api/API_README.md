# Brasaland Incident Analyzer API
## Phase 2A Implementation

A FastAPI backend for analyzing restaurant incident reports from CSV files.

### Overview

The API provides endpoints for uploading incident CSV files, analyzing them against business rules, and exporting results. It uses the shared analysis module from Phase 1, ensuring identical validation logic across CLI and API.

### Quick Start

#### Installation

```bash
# Install dependencies
cd services/api
pip install -r requirements.txt
```

#### Running the API

```bash
# Start the server (runs on http://localhost:8000)
python main.py

# Or using uvicorn directly
uvicorn main:app --reload
```

#### Testing

```bash
# Run all API tests
pytest test_api.py -v

# Or run from parent directory
python -m pytest services/api/test_api.py -v
```

### API Endpoints

#### Health Check
```
GET /health
```

Returns API status.

**Response (200 OK):**
```json
{
  "status": "ok",
  "service": "Brasaland Incident Analyzer API"
}
```

#### Analyze Incidents
```
POST /api/incidents/analyze
```

Upload and analyze a CSV file containing incident reports.

**Request:**
- Form parameter: `file` (multipart/form-data, CSV file)

**Response (200 OK):**
```json
{
  "total_records": 100,
  "valid_records": 96,
  "invalid_records": 4,
  "invalid_breakdown": {
    "missing_location_id": 1,
    "invalid_category": 1,
    "empty_description": 1,
    "missing_reporter_id": 0,
    "closed_no_score": 1,
    "invalid_score_range": 0
  },
  "categories": [
    {
      "category": "CUSTOMER_COMPLAINT",
      "count": 29,
      "percentage": "30.2%"
    },
    ...
  ],
  "statuses": [
    {
      "status": "OPEN",
      "count": 32,
      "percentage": "33.3%"
    },
    ...
  ],
  "closed_records": 50,
  "scored_records": 50,
  "average_satisfaction_score": 3.46,
  "satisfaction_distribution": [
    {
      "score": 1,
      "count": 4,
      "label": "Very dissatisfied"
    },
    ...
  ]
}
```

**Error Responses:**

```
400 Bad Request
```
- Empty file
- Invalid UTF-8 encoding
- Missing required CSV headers
- Non-CSV file type

```
500 Internal Server Error
```
- Unexpected server error

#### Export Results
```
GET /api/incidents/results/export
```

Download the latest successful analysis as a CSV file.

**Response (200 OK):**
- Returns `results.csv` with one row per metric
- Columns: `metric`, `value`, `percentage`

**Error Response (400 Bad Request):**
- If no analysis has been performed yet

### CORS Configuration

CORS is enabled for all origins, methods, and headers:
```python
allow_origins=["*"]
allow_methods=["*"]
allow_headers=["*"]
```

This allows frontend applications to make requests from any domain.

### Architecture

#### Shared Module Design

The analysis logic is extracted into `/shared/brasaland_analysis.py`, which is used by:
- CLI script (`scripts/analyze.py`)
- API backend (`services/api/main.py`)
- Tests (both CLI and API)

This ensures identical behavior across all interfaces.

#### Key Functions

**Analysis Functions:**
- `analyze_csv_file(filepath)` - Analyze CSV file from disk
- `analyze_csv_bytes(content)` - Analyze CSV from bytes (used by API)
- `format_analysis_output(result, filepath)` - Format console output
- `result_to_csv_rows(result)` - Generate CSV export rows

**Validation Functions:**
- `validate_record(row)` - Validate single record
- Individual field validators for each CSV column

#### Data Structure

`ValidationResult` dataclass holds:
- Record counts (total, valid, invalid)
- Invalid record breakdown (6 error types)
- Category and status distributions
- Satisfaction score data

### Error Handling

The API handles:
- **Empty files** → 400 "Uploaded file is empty"
- **Invalid UTF-8** → 400 "File is not valid UTF-8"
- **Missing headers** → 400 "CSV missing required headers"
- **Non-CSV files** → 400 "File must be a CSV file"
- **No prior analysis** → 400 "No analysis available. Upload and analyze a CSV file first."
- **Unexpected errors** → 500 with error message

### Testing

#### Test Coverage

**13 comprehensive API tests:**
- Health check (1 test)
- Analysis endpoint:
  - Valid CSV upload (1 test)
  - Invalid record detection (1 test)
  - Category distribution (1 test)
  - Satisfaction scores (1 test)
  - Empty file error (1 test)
  - Invalid UTF-8 error (1 test)
  - Missing headers error (1 test)
  - Non-CSV file error (1 test)
- Export endpoint:
  - Export before analysis error (1 test)
  - Export after analysis (1 test)
  - CSV format validation (1 test)
- Data integrity:
  - Analysis isolation (1 test)

**30 CLI tests:**
- Validation functions (17 tests)
- Record validation (4 tests)
- CSV analysis (6 tests)
- CSV bytes analysis (1 test)
- CSV export (2 tests)

**Total: 43 tests, 100% pass rate**

### Usage Examples

#### Curl Upload and Analyze

```bash
curl -X POST http://localhost:8000/api/incidents/analyze \
  -F "file=@incidents.csv"
```

#### Python Client

```python
import requests

with open('incidents.csv', 'rb') as f:
    files = {'file': f}
    response = requests.post(
        'http://localhost:8000/api/incidents/analyze',
        files=files
    )

result = response.json()
print(f"Valid records: {result['valid_records']}")
print(f"Invalid records: {result['invalid_records']}")
print(f"Avg satisfaction: {result['average_satisfaction_score']}")
```

#### Export Results

```bash
curl -X GET http://localhost:8000/api/incidents/results/export \
  -o results.csv
```

### Integration with Frontend

The API is designed for frontend integration:

1. **Upload CSV:**
   ```javascript
   const formData = new FormData();
   formData.append('file', fileInput.files[0]);

   const response = await fetch('/api/incidents/analyze', {
     method: 'POST',
     body: formData
   });
   const result = await response.json();
   ```

2. **Display Results:**
   - Use `result.valid_records`, `result.invalid_records` for counts
   - Use `result.categories` for category breakdown chart
   - Use `result.statuses` for status distribution
   - Use `result.satisfaction_distribution` for score chart

3. **Export Results:**
   ```javascript
   const response = await fetch('/api/incidents/results/export');
   const blob = await response.blob();
   const url = window.URL.createObjectURL(blob);
   const a = document.createElement('a');
   a.href = url;
   a.download = 'results.csv';
   a.click();
   ```

### Dependencies

- **fastapi** - Web framework
- **uvicorn** - ASGI server
- **pydantic** - Data validation
- **python-multipart** - Multipart form parsing
- **pytest** - Testing framework
- **httpx** - HTTP client for testing

### File Structure

```
services/api/
├── main.py              # FastAPI application
├── test_api.py          # API tests
├── requirements.txt     # Python dependencies
└── __init__.py          # Package marker

shared/
├── brasaland_analysis.py # Shared analysis module
└── __init__.py          # Package marker

scripts/
├── analyze.py           # CLI script (uses shared module)
└── test_analyze.py      # CLI tests (uses shared module)
```

### Future Enhancements

**Phase 2B:**
- Database persistence for analysis history
- Authentication and authorization
- Rate limiting

**Phase 3:**
- Web dashboard frontend
- Real-time analysis updates via WebSocket
- Trend analysis over time

**Phase 4:**
- Advanced analytics (anomaly detection, predictions)
- Automated alerts
- Multi-user support

### Performance

- Streaming CSV parsing (memory efficient)
- O(1) location/category validation using sets
- Suitable for 1000+ row CSV files
- Fast response times on typical hardware

### Security

- UTF-8 encoding validation
- CSV header validation
- Input sanitization (no hardcoded data retention)
- CORS properly configured for browser requests
- No sensitive data logged

### License

Internal - Brasaland Digital Team
