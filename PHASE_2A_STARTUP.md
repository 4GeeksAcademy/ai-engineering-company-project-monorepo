# Brasaland Incident Analyzer - Phase 2A Startup Guide

## Project Overview

The Brasaland Incident Analyzer now has both a **CLI interface** and a **FastAPI backend** that share a common analysis module. This ensures identical behavior across all interfaces.

### Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Frontend (Phase 3)                    │
└──────────────────────┬──────────────────────────────────┘
                       │ HTTP/REST
┌──────────────────────▼──────────────────────────────────┐
│          FastAPI Backend (Phase 2A)                      │
│   - POST /api/incidents/analyze (CSV upload)             │
│   - GET /api/incidents/results/export (download CSV)     │
└──────────────────────┬──────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────┐
│      Shared Analysis Module (shared/)                    │
│   - Validation functions                                │
│   - Analysis functions                                   │
│   - Export functions                                     │
│   - Used by: CLI + API                                   │
└──────────────────────┬──────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────┐
│          CLI Interface (Phase 1)                         │
│   - python analyze.py <csv_file>                        │
│   - Console output + interactive export                  │
└──────────────────────────────────────────────────────────┘
```

## Installation

### Prerequisites

- Python 3.8+
- pip

### Setup Steps

1. **Install API dependencies:**
```bash
cd services/api
pip install -r requirements.txt
cd ../..
```

2. **Verify installation:**
```bash
python -c "import fastapi; print('FastAPI installed')"
python -c "import sys; sys.path.insert(0, '.'); from shared.brasaland_analysis import ValidationResult; print('Shared module available')"
```

## Running the Services

### Option 1: CLI (Local File Analysis)

```bash
# Analyze a CSV file interactively
python scripts/analyze.py <path-to-csv-file>

# Example
python scripts/analyze.py incidents.csv
```

**Output:**
- Console summary with all statistics
- Interactive prompt: "Export results to CSV? [y / n]"
- Optional results.csv file generation

### Option 2: API Server

```bash
# Start the API server (default: http://localhost:8000)
cd services/api
python main.py

# Or using uvicorn with auto-reload for development
cd services/api
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Available Endpoints:**
- `GET http://localhost:8000/health` - Health check
- `POST http://localhost:8000/api/incidents/analyze` - Upload CSV
- `GET http://localhost:8000/api/incidents/results/export` - Download results.csv

**Interactive API Documentation:**
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Option 3: Both Simultaneously (Development)

**Terminal 1 - API Server:**
```bash
cd services/api
python main.py
# Runs on port 8000
```

**Terminal 2 - CLI or Development:**
```bash
# Test CLI
python scripts/analyze.py test.csv

# Or run tests
python -m pytest services/api/test_api.py -v
```

## Testing

### Run All Tests

```bash
# CLI Tests (30 tests)
python scripts/test_analyze.py -v

# API Tests (13 tests)
python -m pytest services/api/test_api.py -v

# Combined output
python scripts/test_analyze.py 2>&1 | grep -E "^Ran|^OK"
python -m pytest services/api/test_api.py -q
```

### Expected Output

```
CLI Tests: Ran 30 tests ... OK
API Tests: 13 passed
```

**Total: 43 tests, 100% pass rate**

## Usage Examples

### CLI Example

```bash
# Analyze incidents.csv with interactive export
$ python scripts/analyze.py incidents.csv

# Output:
# ============================================================
#   BRASALAND — INCIDENT REPORT ANALYSIS
#   Source file: incidents.csv
# ============================================================
#
# TOTAL RECORDS IN FILE .......... 100
#   ├─ Valid records ................ 96
#   └─ Invalid / incomplete .......... 4
# ...

# Export results to CSV? [y / n]: y
# ✓ Results exported to results.csv
```

### API Example (Curl)

```bash
# 1. Start the API
cd services/api
python main.py

# 2. Upload and analyze (in another terminal)
curl -X POST http://localhost:8000/api/incidents/analyze \
  -F "file=@incidents.csv" \
  -H "Accept: application/json"

# 3. Export results
curl -X GET http://localhost:8000/api/incidents/results/export \
  -o results.csv
```

### API Example (Python)

```python
import requests

# Analyze CSV
with open('incidents.csv', 'rb') as f:
    response = requests.post(
        'http://localhost:8000/api/incidents/analyze',
        files={'file': f}
    )

result = response.json()

print(f"Total: {result['total_records']}")
print(f"Valid: {result['valid_records']}")
print(f"Invalid: {result['invalid_records']}")
print(f"Avg satisfaction: {result['average_satisfaction_score']}")

# Export results
response = requests.get('http://localhost:8000/api/incidents/results/export')
with open('results.csv', 'wb') as f:
    f.write(response.content)
```

## File Structure

```
/workspaces/ai-engineering-company-project-monorepo/

shared/
  ├── __init__.py                 # Package marker
  ├── brasaland_analysis.py       # Shared validation & analysis logic
  └── SHARED_MODULE_README.md     # Module documentation

scripts/
  ├── analyze.py                  # CLI script (uses shared module)
  ├── test_analyze.py             # CLI tests (30 tests)
  └── ANALYZER_README.md          # CLI documentation

services/api/
  ├── __init__.py                 # Package marker
  ├── main.py                     # FastAPI application
  ├── test_api.py                 # API tests (13 tests)
  ├── requirements.txt            # Python dependencies
  └── API_README.md               # API documentation
```

## Troubleshooting

### Issue: ModuleNotFoundError: No module named 'shared'

**Solution:** Make sure you're running from the monorepo root directory:
```bash
cd /workspaces/ai-engineering-company-project-monorepo
python scripts/analyze.py <file>
```

### Issue: "Uploaded file is empty"

**Solution:** Ensure the CSV file has content and proper headers:
```bash
head incidents.csv
# Should show header row with: incident_id,date,location_id,category,description,status,customer_id,satisfaction_score,reporter_id
```

### Issue: Port 8000 already in use

**Solution:** Use a different port:
```bash
cd services/api
python -c "
import uvicorn
from main import app
uvicorn.run(app, host='0.0.0.0', port=8001)
"
```

### Issue: Tests fail with import errors

**Solution:** Install dependencies first:
```bash
cd services/api
pip install -r requirements.txt
cd ../..
python scripts/test_analyze.py
```

## Development Workflow

### Making Changes to Validation Logic

1. **Update the shared module:**
   ```bash
   vim shared/brasaland_analysis.py
   ```

2. **Run tests to verify:**
   ```bash
   python scripts/test_analyze.py -v
   python -m pytest services/api/test_api.py -v
   ```

3. **Both CLI and API automatically use the updated logic**

### Adding New Validation Rules

1. Create a new validator function in `shared/brasaland_analysis.py`
2. Add it to `validate_record()` function
3. Add corresponding test in `scripts/test_analyze.py`
4. Run tests to verify
5. API endpoint automatically handles the change

### Testing New CSV Features

```python
# Create test CSV
records = [
    {'incident_id': 'BRS-000001', ...}
]

# Test CLI
python scripts/analyze.py test.csv

# Test API
# 1. Start server: cd services/api && python main.py
# 2. Upload: curl -X POST ... -F "file=@test.csv"
```

## Performance Considerations

- **CSV Files:** Tested with 1000+ rows
- **Memory Usage:** Streaming parser (not loading entire file)
- **API Response Time:** <100ms for typical incidents (100 records)
- **Export Time:** <50ms for CSV generation

## Security Notes

✅ **Secure:**
- UTF-8 encoding validation
- CSV header validation
- Input sanitization
- No sensitive data logged
- No external AI service calls
- CORS properly configured

❌ **Not Implemented (Phase 2+):**
- Authentication/authorization
- Database persistence
- Encrypted storage
- Rate limiting
- Audit logging

## Next Steps (Future Phases)

**Phase 2B:**
- Database persistence for analysis history
- Authentication with JWT tokens
- User management and permissions

**Phase 3:**
- React/Vue frontend dashboard
- Real-time WebSocket updates
- Interactive charts and analytics

**Phase 4:**
- Advanced analytics (trends, predictions)
- Automated alerts and notifications
- Machine learning integration

## Support

For issues or questions:
1. Check the README files in each directory
2. Run tests to verify setup
3. Review the BRIEFING document for business rules
4. Check the actual CSV file format matches requirements

## Quick Reference

| Task | Command |
|------|---------|
| Analyze file (CLI) | `python scripts/analyze.py file.csv` |
| Start API | `cd services/api && python main.py` |
| Run all tests | `python scripts/test_analyze.py && python -m pytest services/api/test_api.py` |
| Check API status | `curl http://localhost:8000/health` |
| View API docs | Open http://localhost:8000/docs in browser |
| Upload CSV via API | `curl -F "file=@file.csv" http://localhost:8000/api/incidents/analyze` |
| Export results | `curl http://localhost:8000/api/incidents/results/export -o results.csv` |
