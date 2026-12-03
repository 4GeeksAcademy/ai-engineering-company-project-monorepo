"""
Automated tests for Brasaland Incident Analyzer API
Tests with fictional data only - no customer data accessed
"""

import csv
import sys
import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from services.api.main import app


client = TestClient(app)


def create_csv_file(records: list) -> tuple:
    """
    Create a CSV file in memory.
    Returns (filename, file_bytes)
    """
    output = io.StringIO()
    fieldnames = [
        'incident_id', 'date', 'location_id', 'category',
        'description', 'status', 'customer_id', 'satisfaction_score', 'reporter_id'
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(records)

    csv_bytes = output.getvalue().encode('utf-8')
    return 'test.csv', csv_bytes


class TestAPIHealth:
    """Test API health check"""

    def test_health_check(self):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"


class TestAnalysisEndpoint:
    """Test POST /api/incidents/analyze"""

    def test_valid_csv_upload(self):
        """Test uploading valid CSV file"""
        records = [
            {
                'incident_id': 'BRS-000001',
                'date': '2024-01-01',
                'location_id': 'COL-01',
                'category': 'EQUIPMENT',
                'description': 'Valid equipment issue',
                'status': 'OPEN',
                'customer_id': '',
                'satisfaction_score': '',
                'reporter_id': 'MGR-01'
            },
            {
                'incident_id': 'BRS-000002',
                'date': '2024-01-01',
                'location_id': 'COL-01',
                'category': 'FOOD_QUALITY',
                'description': 'Quality issue resolved',
                'status': 'CLOSED',
                'customer_id': 'CLI-000001',
                'satisfaction_score': '4',
                'reporter_id': 'MGR-01'
            }
        ]

        filename, csv_bytes = create_csv_file(records)

        response = client.post(
            "/api/incidents/analyze",
            files={"file": (filename, io.BytesIO(csv_bytes), "text/csv")}
        )

        assert response.status_code == 200
        data = response.json()

        assert data["total_records"] == 2
        assert data["valid_records"] == 2
        assert data["invalid_records"] == 0
        assert data["closed_records"] == 1
        assert data["scored_records"] == 1
        assert data["average_satisfaction_score"] == 4.0

    def test_invalid_records_detection(self):
        """Test detection of all invalid record types"""
        records = [
            # Valid record
            {
                'incident_id': 'BRS-000001',
                'date': '2024-01-01',
                'location_id': 'COL-01',
                'category': 'EQUIPMENT',
                'description': 'Valid record here',
                'status': 'OPEN',
                'customer_id': '',
                'satisfaction_score': '',
                'reporter_id': 'MGR-01'
            },
            # Missing location_id
            {
                'incident_id': 'BRS-000002',
                'date': '2024-01-01',
                'location_id': '',
                'category': 'SUPPLY',
                'description': 'Missing location case',
                'status': 'OPEN',
                'customer_id': '',
                'satisfaction_score': '',
                'reporter_id': 'MGR-02'
            },
            # Invalid category
            {
                'incident_id': 'BRS-000003',
                'date': '2024-01-01',
                'location_id': 'COL-02',
                'category': 'INVALID_CAT',
                'description': 'Invalid category test',
                'status': 'OPEN',
                'customer_id': '',
                'satisfaction_score': '',
                'reporter_id': 'MGR-03'
            },
            # Closed without score
            {
                'incident_id': 'BRS-000004',
                'date': '2024-01-01',
                'location_id': 'COL-03',
                'category': 'STAFF',
                'description': 'Closed case no score',
                'status': 'CLOSED',
                'customer_id': '',
                'satisfaction_score': '',
                'reporter_id': 'MGR-04'
            },
        ]

        filename, csv_bytes = create_csv_file(records)

        response = client.post(
            "/api/incidents/analyze",
            files={"file": (filename, io.BytesIO(csv_bytes), "text/csv")}
        )

        assert response.status_code == 200
        data = response.json()

        assert data["total_records"] == 4
        assert data["valid_records"] == 1
        assert data["invalid_records"] == 3
        assert data["invalid_breakdown"]["missing_location_id"] == 1
        assert data["invalid_breakdown"]["invalid_category"] == 1
        assert data["invalid_breakdown"]["closed_no_score"] == 1

    def test_category_distribution(self):
        """Test category counting is correct"""
        records = [
            {'incident_id': f'BRS-{i:06d}', 'date': '2024-01-01', 'location_id': 'COL-01',
             'category': 'CUSTOMER_COMPLAINT', 'description': 'Test record', 'status': 'OPEN',
             'customer_id': '', 'satisfaction_score': '', 'reporter_id': 'MGR-01'}
            for i in range(3)
        ] + [
            {'incident_id': f'BRS-{i:06d}', 'date': '2024-01-01', 'location_id': 'COL-01',
             'category': 'EQUIPMENT', 'description': 'Test record', 'status': 'OPEN',
             'customer_id': '', 'satisfaction_score': '', 'reporter_id': 'MGR-01'}
            for i in range(3, 5)
        ]

        filename, csv_bytes = create_csv_file(records)

        response = client.post(
            "/api/incidents/analyze",
            files={"file": (filename, io.BytesIO(csv_bytes), "text/csv")}
        )

        assert response.status_code == 200
        data = response.json()

        categories_dict = {c["category"]: c["count"] for c in data["categories"]}
        assert categories_dict["CUSTOMER_COMPLAINT"] == 3
        assert categories_dict["EQUIPMENT"] == 2
        assert categories_dict["SUPPLY"] == 0

    def test_satisfaction_scores(self):
        """Test satisfaction score tracking"""
        records = [
            {'incident_id': f'BRS-{i:06d}', 'date': '2024-01-01', 'location_id': 'COL-01',
             'category': 'EQUIPMENT', 'description': 'Test record', 'status': 'CLOSED',
             'customer_id': '', 'satisfaction_score': str((i % 5) + 1), 'reporter_id': 'MGR-01'}
            for i in range(10)
        ]

        filename, csv_bytes = create_csv_file(records)

        response = client.post(
            "/api/incidents/analyze",
            files={"file": (filename, io.BytesIO(csv_bytes), "text/csv")}
        )

        assert response.status_code == 200
        data = response.json()

        assert data["closed_records"] == 10
        assert data["scored_records"] == 10
        assert data["average_satisfaction_score"] == 3.0

        dist_dict = {s["score"]: s["count"] for s in data["satisfaction_distribution"]}
        assert dist_dict[1] == 2
        assert dist_dict[2] == 2
        assert dist_dict[3] == 2
        assert dist_dict[4] == 2
        assert dist_dict[5] == 2

    def test_empty_file_error(self):
        """Test error when uploading empty file"""
        response = client.post(
            "/api/incidents/analyze",
            files={"file": ("test.csv", io.BytesIO(b""), "text/csv")}
        )

        assert response.status_code == 400
        assert "empty" in response.json()["detail"].lower()

    def test_invalid_utf8_error(self):
        """Test error when file is not valid UTF-8"""
        invalid_bytes = b'\x80\x81\x82\x83'

        response = client.post(
            "/api/incidents/analyze",
            files={"file": ("test.csv", io.BytesIO(invalid_bytes), "text/csv")}
        )

        assert response.status_code == 400
        assert "utf-8" in response.json()["detail"].lower()

    def test_missing_headers_error(self):
        """Test error when CSV missing required headers"""
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['incident_id', 'date'])  # Missing required columns
        writer.writerow(['BRS-000001', '2024-01-01'])

        csv_bytes = output.getvalue().encode('utf-8')

        response = client.post(
            "/api/incidents/analyze",
            files={"file": ("test.csv", io.BytesIO(csv_bytes), "text/csv")}
        )

        assert response.status_code == 400
        assert "header" in response.json()["detail"].lower()

    def test_non_csv_file_error(self):
        """Test error when uploading non-CSV file"""
        response = client.post(
            "/api/incidents/analyze",
            files={"file": ("test.txt", io.BytesIO(b"not a csv"), "text/plain")}
        )

        assert response.status_code == 400
        assert "csv" in response.json()["detail"].lower()


class TestExportEndpoint:
    """Test GET /api/incidents/results/export"""

    def test_export_before_analysis_error(self):
        """Test error when requesting export before any analysis"""
        # Reset state first
        client.post("/api/test/reset")

        # Should fail because no analysis has been done
        response = client.get("/api/incidents/results/export")
        assert response.status_code == 400
        assert "no analysis" in response.json()["detail"].lower()

    def test_export_after_analysis(self):
        """Test successful export after analysis"""
        # First, run an analysis
        records = [
            {
                'incident_id': 'BRS-000001',
                'date': '2024-01-01',
                'location_id': 'COL-01',
                'category': 'EQUIPMENT',
                'description': 'Valid record for export',
                'status': 'OPEN',
                'customer_id': '',
                'satisfaction_score': '',
                'reporter_id': 'MGR-01'
            }
        ]

        filename, csv_bytes = create_csv_file(records)

        response = client.post(
            "/api/incidents/analyze",
            files={"file": (filename, io.BytesIO(csv_bytes), "text/csv")}
        )
        assert response.status_code == 200

        # Now test export
        response = client.get("/api/incidents/results/export")

        assert response.status_code == 200
        assert "text/csv" in response.headers.get("content-type", "")
        assert "results.csv" in response.headers.get("content-disposition", "")

        # Verify CSV content
        content = response.text
        assert "metric" in content
        assert "value" in content
        assert "Total records" in content

    def test_export_csv_format(self):
        """Test that export CSV has correct format"""
        # Run analysis first
        records = [
            {
                'incident_id': 'BRS-000001',
                'date': '2024-01-01',
                'location_id': 'COL-01',
                'category': 'EQUIPMENT',
                'description': 'Test for export format',
                'status': 'CLOSED',
                'customer_id': 'CLI-000001',
                'satisfaction_score': '4',
                'reporter_id': 'MGR-01'
            }
        ]

        filename, csv_bytes = create_csv_file(records)

        response = client.post(
            "/api/incidents/analyze",
            files={"file": (filename, io.BytesIO(csv_bytes), "text/csv")}
        )
        assert response.status_code == 200

        # Export
        response = client.get("/api/incidents/results/export")
        assert response.status_code == 200

        # Parse CSV
        csv_text = response.text
        reader = csv.DictReader(io.StringIO(csv_text))
        rows = list(reader)

        # Verify structure
        assert len(rows) > 0

        # Check for expected metrics
        metrics = [r["metric"] for r in rows if r["metric"]]
        assert "Total records" in metrics
        assert "Valid records" in metrics


class TestDataIntegrity:
    """Test data integrity across multiple analyses"""

    def test_analysis_isolation(self):
        """Test that multiple analyses don't interfere"""
        # First analysis
        records1 = [
            {
                'incident_id': 'BRS-000001',
                'date': '2024-01-01',
                'location_id': 'COL-01',
                'category': 'EQUIPMENT',
                'description': 'First analysis record',
                'status': 'OPEN',
                'customer_id': '',
                'satisfaction_score': '',
                'reporter_id': 'MGR-01'
            }
        ]

        filename1, csv_bytes1 = create_csv_file(records1)
        response1 = client.post(
            "/api/incidents/analyze",
            files={"file": (filename1, io.BytesIO(csv_bytes1), "text/csv")}
        )
        data1 = response1.json()

        # Second analysis
        records2 = [
            {
                'incident_id': 'BRS-000002',
                'date': '2024-01-01',
                'location_id': 'COL-02',
                'category': 'SUPPLY',
                'description': 'Second analysis record',
                'status': 'OPEN',
                'customer_id': '',
                'satisfaction_score': '',
                'reporter_id': 'MGR-02'
            },
            {
                'incident_id': 'BRS-000003',
                'date': '2024-01-01',
                'location_id': 'COL-03',
                'category': 'STAFF',
                'description': 'Second record item two',
                'status': 'OPEN',
                'customer_id': '',
                'satisfaction_score': '',
                'reporter_id': 'MGR-03'
            }
        ]

        filename2, csv_bytes2 = create_csv_file(records2)
        response2 = client.post(
            "/api/incidents/analyze",
            files={"file": (filename2, io.BytesIO(csv_bytes2), "text/csv")}
        )
        data2 = response2.json()

        # Verify they're different
        assert data1["total_records"] == 1
        assert data2["total_records"] == 2

        # Export should contain latest analysis
        response = client.get("/api/incidents/results/export")
        assert response.status_code == 200
        content = response.text
        # Should reference the second analysis (2 records)
        assert "2" in content


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
