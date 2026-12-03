#!/usr/bin/env python3
"""
Automated tests for Brasaland Incident Report Analyzer
Tests with fictional data only - no customer data accessed
"""

import csv
import sys
import tempfile
from pathlib import Path
import unittest
from io import StringIO

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from shared.brasaland_analysis import (
    validate_incident_id, validate_date, validate_location_id,
    validate_category, validate_description, validate_reporter_id,
    validate_customer_id, validate_satisfaction_score, validate_record,
    analyze_csv_file, ValidationResult, analyze_csv_bytes, result_to_csv_rows
)


class TestValidationFunctions(unittest.TestCase):
    """Test individual validation functions"""

    def test_incident_id_valid(self):
        self.assertTrue(validate_incident_id('BRS-000001'))
        self.assertTrue(validate_incident_id('BRS-999999'))

    def test_incident_id_invalid(self):
        self.assertFalse(validate_incident_id(''))
        self.assertFalse(validate_incident_id('BRS-00001'))  # Too short
        self.assertFalse(validate_incident_id('BRS-0000001'))  # Too long
        self.assertFalse(validate_incident_id('XYZ-000001'))  # Wrong prefix
        self.assertFalse(validate_incident_id('BRS-ABCDEF'))  # Non-numeric

    def test_date_valid(self):
        self.assertTrue(validate_date('2024-01-15'))
        self.assertTrue(validate_date('2000-12-31'))
        self.assertTrue(validate_date('2050-06-15'))

    def test_date_invalid(self):
        self.assertFalse(validate_date(''))
        self.assertFalse(validate_date('01-15-2024'))  # Wrong format
        self.assertFalse(validate_date('2024-13-01'))  # Invalid month
        self.assertFalse(validate_date('2024-01-32'))  # Invalid day
        self.assertFalse(validate_date('2024/01/15'))  # Wrong separator

    def test_location_id_valid(self):
        # Colombia locations
        for i in range(1, 11):
            self.assertTrue(validate_location_id(f'COL-{i:02d}'))
        # Florida locations
        for i in range(1, 5):
            self.assertTrue(validate_location_id(f'FLA-{i:02d}'))

    def test_location_id_invalid(self):
        self.assertFalse(validate_location_id(''))
        self.assertFalse(validate_location_id('COL-00'))  # Out of range
        self.assertFalse(validate_location_id('COL-11'))  # Out of range
        self.assertFalse(validate_location_id('FLA-05'))  # Out of range
        self.assertFalse(validate_location_id('BOG-01'))  # Invalid code

    def test_category_valid(self):
        for cat in ['CUSTOMER_COMPLAINT', 'EQUIPMENT', 'SUPPLY', 'FOOD_QUALITY', 'STAFF']:
            self.assertTrue(validate_category(cat))

    def test_category_invalid(self):
        self.assertFalse(validate_category(''))
        self.assertFalse(validate_category('INVALID'))
        self.assertFalse(validate_category('customer_complaint'))  # Case sensitive

    def test_description_valid(self):
        self.assertTrue(validate_description('Minimum five char desc'))
        self.assertTrue(validate_description('12345'))  # Exactly 5
        self.assertTrue(validate_description('A very long description that exceeds minimum requirements'))

    def test_description_invalid(self):
        self.assertFalse(validate_description(''))
        self.assertFalse(validate_description('1234'))  # Too short
        self.assertFalse(validate_description('abc'))  # Too short

    def test_reporter_id_valid(self):
        self.assertTrue(validate_reporter_id('MGR-01'))
        self.assertTrue(validate_reporter_id('MGR-99'))

    def test_reporter_id_invalid(self):
        self.assertFalse(validate_reporter_id(''))
        self.assertFalse(validate_reporter_id('MGR-1'))  # Too short
        self.assertFalse(validate_reporter_id('MGR-001'))  # Too long
        self.assertFalse(validate_reporter_id('MG-01'))  # Wrong prefix

    def test_customer_id_optional(self):
        self.assertTrue(validate_customer_id(''))  # Empty is OK
        self.assertTrue(validate_customer_id('CLI-000001'))  # Valid format

    def test_customer_id_invalid(self):
        self.assertFalse(validate_customer_id('CLI-00001'))  # Too short
        self.assertFalse(validate_customer_id('CLI-0000001'))  # Too long
        self.assertFalse(validate_customer_id('CUS-000001'))  # Wrong prefix

    def test_satisfaction_score_not_required_for_open(self):
        is_valid, is_required = validate_satisfaction_score('', 'OPEN')
        self.assertTrue(is_valid)
        self.assertFalse(is_required)

    def test_satisfaction_score_required_for_closed(self):
        # Valid score
        is_valid, is_required = validate_satisfaction_score('3', 'CLOSED')
        self.assertTrue(is_valid)
        self.assertFalse(is_required)

        # Missing score
        is_valid, is_required = validate_satisfaction_score('', 'CLOSED')
        self.assertFalse(is_valid)
        self.assertTrue(is_required)

        # Out of range
        is_valid, is_required = validate_satisfaction_score('6', 'CLOSED')
        self.assertFalse(is_valid)
        self.assertFalse(is_required)

    def test_satisfaction_score_valid_range(self):
        for score in ['1', '2', '3', '4', '5']:
            is_valid, _ = validate_satisfaction_score(score, 'CLOSED')
            self.assertTrue(is_valid)


class TestRecordValidation(unittest.TestCase):
    """Test complete record validation"""

    def test_valid_record(self):
        record = {
            'incident_id': 'BRS-000001',
            'date': '2024-01-15',
            'location_id': 'COL-01',
            'category': 'EQUIPMENT',
            'description': 'Oven malfunction in kitchen',
            'status': 'CLOSED',
            'customer_id': 'CLI-000001',
            'satisfaction_score': '4',
            'reporter_id': 'MGR-01'
        }
        is_valid, errors = validate_record(record)
        self.assertTrue(is_valid)
        self.assertEqual(len(errors), 0)

    def test_valid_open_record_no_score(self):
        record = {
            'incident_id': 'BRS-000002',
            'date': '2024-01-15',
            'location_id': 'FLA-02',
            'category': 'CUSTOMER_COMPLAINT',
            'description': 'Long wait time for service',
            'status': 'OPEN',
            'customer_id': '',
            'satisfaction_score': '',
            'reporter_id': 'MGR-05'
        }
        is_valid, errors = validate_record(record)
        self.assertTrue(is_valid)
        self.assertEqual(len(errors), 0)

    def test_multiple_errors_single_invalid(self):
        """Record with multiple errors should count as 1 invalid record"""
        record = {
            'incident_id': 'BRS-000003',
            'date': '2024-01-15',
            'location_id': '',  # Missing
            'category': 'INVALID',  # Invalid
            'description': 'tiny',  # Too short (less than 5)
            'status': 'CLOSED',
            'customer_id': '',
            'satisfaction_score': '',  # Missing required
            'reporter_id': 'MGR-01'
        }
        is_valid, errors = validate_record(record)
        self.assertFalse(is_valid)
        self.assertEqual(len(errors), 4)  # 4 different error types

    def test_closed_missing_score(self):
        record = {
            'incident_id': 'BRS-000004',
            'date': '2024-01-15',
            'location_id': 'COL-05',
            'category': 'SUPPLY',
            'description': 'Stock shortage detected',
            'status': 'CLOSED',
            'customer_id': '',
            'satisfaction_score': '',  # Missing required
            'reporter_id': 'MGR-03'
        }
        is_valid, errors = validate_record(record)
        self.assertFalse(is_valid)
        self.assertIn('closed_no_score', errors)


class TestCSVAnalysis(unittest.TestCase):
    """Test complete CSV analysis workflow"""

    def create_test_csv(self, records: list) -> Path:
        """Create a temporary CSV file with test records"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'incident_id', 'date', 'location_id', 'category',
                'description', 'status', 'customer_id', 'satisfaction_score', 'reporter_id'
            ])
            writer.writeheader()
            writer.writerows(records)
            return Path(f.name)

    def test_analyze_valid_records(self):
        """Test analysis with all valid records"""
        records = [
            {
                'incident_id': 'BRS-000001',
                'date': '2024-01-15',
                'location_id': 'COL-01',
                'category': 'EQUIPMENT',
                'description': 'Oven malfunction in kitchen area',
                'status': 'CLOSED',
                'customer_id': 'CLI-000001',
                'satisfaction_score': '4',
                'reporter_id': 'MGR-01'
            },
            {
                'incident_id': 'BRS-000002',
                'date': '2024-01-15',
                'location_id': 'FLA-02',
                'category': 'CUSTOMER_COMPLAINT',
                'description': 'Long wait time for service delivery',
                'status': 'OPEN',
                'customer_id': '',
                'satisfaction_score': '',
                'reporter_id': 'MGR-05'
            }
        ]

        csv_file = self.create_test_csv(records)
        try:
            result, error = analyze_csv_file(str(csv_file))
            self.assertEqual(result.total_records, 2)
            self.assertEqual(result.valid_records, 2)
            self.assertEqual(result.invalid_records, 0)
            self.assertEqual(result.category_counts['EQUIPMENT'], 1)
            self.assertEqual(result.category_counts['CUSTOMER_COMPLAINT'], 1)
            self.assertEqual(result.status_counts['CLOSED'], 1)
            self.assertEqual(result.status_counts['OPEN'], 1)
        finally:
            csv_file.unlink()

    def test_analyze_invalid_records(self):
        """Test analysis with various invalid records"""
        records = [
            # Valid record
            {
                'incident_id': 'BRS-000001',
                'date': '2024-01-15',
                'location_id': 'COL-01',
                'category': 'EQUIPMENT',
                'description': 'Valid description here',
                'status': 'OPEN',
                'customer_id': '',
                'satisfaction_score': '',
                'reporter_id': 'MGR-01'
            },
            # Missing location_id
            {
                'incident_id': 'BRS-000002',
                'date': '2024-01-15',
                'location_id': '',
                'category': 'SUPPLY',
                'description': 'Stock shortage problem',
                'status': 'OPEN',
                'customer_id': '',
                'satisfaction_score': '',
                'reporter_id': 'MGR-02'
            },
            # Invalid category
            {
                'incident_id': 'BRS-000003',
                'date': '2024-01-15',
                'location_id': 'COL-02',
                'category': 'INVALID_CAT',
                'description': 'Some description text',
                'status': 'OPEN',
                'customer_id': '',
                'satisfaction_score': '',
                'reporter_id': 'MGR-03'
            },
            # Closed without score
            {
                'incident_id': 'BRS-000004',
                'date': '2024-01-15',
                'location_id': 'COL-03',
                'category': 'STAFF',
                'description': 'Staff conflict incident',
                'status': 'CLOSED',
                'customer_id': '',
                'satisfaction_score': '',
                'reporter_id': 'MGR-04'
            }
        ]

        csv_file = self.create_test_csv(records)
        try:
            result, error = analyze_csv_file(str(csv_file))
            self.assertEqual(result.total_records, 4)
            self.assertEqual(result.valid_records, 1)
            self.assertEqual(result.invalid_records, 3)
            self.assertEqual(result.missing_location_id, 1)
            self.assertEqual(result.invalid_category, 1)
            self.assertEqual(result.closed_no_score, 1)
        finally:
            csv_file.unlink()

    def test_category_distribution(self):
        """Test category counting is correct"""
        records = [
            {'incident_id': f'BRS-{i:06d}', 'date': '2024-01-15', 'location_id': 'COL-01',
             'category': 'CUSTOMER_COMPLAINT', 'description': 'Test record', 'status': 'OPEN',
             'customer_id': '', 'satisfaction_score': '', 'reporter_id': 'MGR-01'}
            for i in range(3)
        ] + [
            {'incident_id': f'BRS-{i:06d}', 'date': '2024-01-15', 'location_id': 'COL-01',
             'category': 'EQUIPMENT', 'description': 'Test record', 'status': 'OPEN',
             'customer_id': '', 'satisfaction_score': '', 'reporter_id': 'MGR-01'}
            for i in range(3, 5)
        ]

        csv_file = self.create_test_csv(records)
        try:
            result, error = analyze_csv_file(str(csv_file))
            self.assertEqual(result.category_counts['CUSTOMER_COMPLAINT'], 3)
            self.assertEqual(result.category_counts['EQUIPMENT'], 2)
            self.assertEqual(result.category_counts['SUPPLY'], 0)
        finally:
            csv_file.unlink()

    def test_satisfaction_score_distribution(self):
        """Test satisfaction score tracking for closed records"""
        records = [
            {'incident_id': f'BRS-{i:06d}', 'date': '2024-01-15', 'location_id': 'COL-01',
             'category': 'EQUIPMENT', 'description': 'Test record', 'status': 'CLOSED',
             'customer_id': '', 'satisfaction_score': str((i % 5) + 1), 'reporter_id': 'MGR-01'}
            for i in range(10)
        ]

        csv_file = self.create_test_csv(records)
        try:
            result, error = analyze_csv_file(str(csv_file))
            self.assertEqual(len(result.satisfaction_scores), 10)
            self.assertEqual(result.score_distribution[1], 2)
            self.assertEqual(result.score_distribution[2], 2)
            self.assertEqual(result.score_distribution[3], 2)
            self.assertEqual(result.score_distribution[4], 2)
            self.assertEqual(result.score_distribution[5], 2)

            # Average should be 3.0
            avg = sum(result.satisfaction_scores) / len(result.satisfaction_scores)
            self.assertEqual(avg, 3.0)
        finally:
            csv_file.unlink()

    def test_empty_file(self):
        """Test handling of empty file"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            # Write only header
            f.write('incident_id,date,location_id,category,description,status,customer_id,satisfaction_score,reporter_id\n')
            csv_file = Path(f.name)

        try:
            result, error = analyze_csv_file(str(csv_file))
            self.assertEqual(result.total_records, 0)
            self.assertEqual(result.valid_records, 0)
        finally:
            csv_file.unlink()

    def test_nonexistent_file(self):
        """Test handling of nonexistent file"""
        result, error = analyze_csv_file('/nonexistent/file.csv')
        self.assertEqual(result.total_records, 0)
        self.assertIn("not found", error.lower())

    def test_missing_header(self):
        """Test handling of CSV with missing required headers"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            # Missing category field
            f.write('incident_id,date,location_id\n')
            f.write('BRS-000001,2024-01-15,COL-01\n')
            csv_file = Path(f.name)

        try:
            result, error = analyze_csv_file(str(csv_file))
            self.assertEqual(result.total_records, 0)
            self.assertIn("header", error.lower())
        finally:
            csv_file.unlink()


class TestCSVBytes(unittest.TestCase):
    """Test CSV analysis from bytes"""

    def create_csv_bytes(self, records: list) -> bytes:
        """Create CSV bytes"""
        output = StringIO()
        writer = csv.DictWriter(output, fieldnames=[
            'incident_id', 'date', 'location_id', 'category',
            'description', 'status', 'customer_id', 'satisfaction_score', 'reporter_id'
        ])
        writer.writeheader()
        writer.writerows(records)
        return output.getvalue().encode('utf-8')

    def test_analyze_bytes_valid(self):
        """Test analyzing CSV from bytes"""
        records = [
            {
                'incident_id': 'BRS-000001',
                'date': '2024-01-15',
                'location_id': 'COL-01',
                'category': 'EQUIPMENT',
                'description': 'Valid description here',
                'status': 'OPEN',
                'customer_id': '',
                'satisfaction_score': '',
                'reporter_id': 'MGR-01'
            }
        ]

        csv_bytes = self.create_csv_bytes(records)
        result, error = analyze_csv_bytes(csv_bytes)

        self.assertEqual(result.total_records, 1)
        self.assertEqual(result.valid_records, 1)
        self.assertEqual(error, "")


class TestCSVExport(unittest.TestCase):
    """Test CSV export functionality"""

    def test_export_format(self):
        """Test that export creates proper CSV structure"""
        result = ValidationResult()
        result.total_records = 10
        result.valid_records = 8
        result.invalid_records = 2
        result.category_counts['EQUIPMENT'] = 3

        rows = result_to_csv_rows(result)

        # Check structure
        self.assertGreater(len(rows), 0)
        self.assertEqual(rows[0], ['metric', 'value', 'percentage'])

        # Check content
        metrics = [row[0] for row in rows]
        self.assertIn('Total records', metrics)
        self.assertIn('Valid records', metrics)


if __name__ == '__main__':
    unittest.main()
