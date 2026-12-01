"""TrackFlow briefing, CSV boundary cases, and CLI regression checks."""

import csv
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from packages.incident_analysis import FIELDS, CsvInputError, analyze, write_csv

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "scripts" / "incidents-trackflow.csv"
VALID_ROW = [
    "TRF-000001", "2024-02-29", "ES", "B2C", "ABCDEFGH", "MRW",
    "DAMAGE", "Short", "CLOSED", "test@example.invalid", "5",
]


def make_csv(*rows):
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(FIELDS)
    writer.writerows(rows)
    return stream.getvalue()


class AnalyzerTests(unittest.TestCase):
    def test_fixture_matches_trackflow_briefing(self):
        fixtures = [FIXTURE]
        if os.environ.get("TRACKFLOW_OFFICIAL_FIXTURE"):
            fixtures.append(Path(os.environ["TRACKFLOW_OFFICIAL_FIXTURE"]))
        for filename in fixtures:
            with self.subTest(filename=filename.name), filename.open(encoding="utf-8-sig", newline="") as stream:
                summary = analyze(stream)
                self.assertEqual((summary["total"], summary["valid"], summary["invalid"]), (100, 95, 5))
                self.assertEqual(summary["categories"], {
                    "LOST_PARCEL": 14, "DELAYED_DELIVERY": 38, "WRONG_ADDRESS": 19,
                    "RETURN_REQUEST": 17, "DAMAGE": 7,
                })
                self.assertEqual(summary["statuses"], {"OPEN": 29, "CLOSED": 52, "DISCARDED": 14})
                self.assertEqual(summary["countries"], {"US": 50, "ES": 45})
                self.assertEqual(summary["satisfaction"], {
                    "average": 3.06, "scored": 52, "scores": {"1": 6, "2": 11, "3": 15, "4": 14, "5": 6},
                })
                self.assertEqual({issue["code"]: issue["count"] for issue in summary["invalid_reasons"]}, {
                    "tracking_number": 1, "carrier_country": 1, "category": 1, "customer_email": 1,
                    "closed_without_score": 1,
                })
                self.assertNotIn("@", str(summary))

    def test_counts_all_reasons_and_one_invalid_record(self):
        invalid = VALID_ROW.copy()
        for column, value in {
            0: "TRF-000002", 1: "2025-02-29", 2: "US", 3: "OTHER",
            4: "ABCDEFG", 7: "Tiny", 8: "closed", 9: "", 10: "5.0",
        }.items():
            invalid[column] = value
        summary = analyze(io.StringIO(make_csv(VALID_ROW, invalid, VALID_ROW)))
        self.assertEqual((summary["total"], summary["valid"], summary["invalid"]), (3, 1, 2))
        codes = {issue["code"] for issue in summary["invalid_reasons"]}
        self.assertEqual(codes, {
            "duplicate_incident_id", "date", "customer_type", "tracking_number", "carrier_country",
            "description", "status", "customer_email", "satisfaction_score",
        })

    def test_score_boundaries_and_multiline_description(self):
        low = VALID_ROW.copy()
        low[10] = "1"
        low[7] = 'Crate says "fragile",\nwrapped twice.'
        open_case = VALID_ROW.copy()
        open_case[0], open_case[8], open_case[10] = "TRF-000002", "OPEN", "5"
        summary = analyze(io.StringIO(make_csv(low, open_case)))
        self.assertEqual(summary["valid"], 2)
        self.assertEqual(summary["satisfaction"]["average"], 1.0)
        self.assertEqual(summary["satisfaction"]["scored"], 1)

    def test_no_scored_or_no_valid_rows(self):
        open_case = VALID_ROW.copy()
        open_case[8], open_case[10] = "OPEN", ""
        self.assertIsNone(analyze(io.StringIO(make_csv(open_case)))["satisfaction"]["average"])
        summary = analyze(io.StringIO(make_csv(VALID_ROW[:-1])))
        self.assertEqual((summary["valid"], summary["invalid"]), (0, 1))
        self.assertIsNone(summary["satisfaction"]["average"])
        self.assertEqual({issue["code"] for issue in summary["invalid_reasons"]},
                         {"row_width", "closed_without_score"})

    def test_file_level_errors(self):
        header = make_csv()
        for contents, message in [
            ("", "empty"), ("bad,header\n", "header"),
            (header, "no incident records"), (header + '"unclosed', "malformed"),
        ]:
            with self.subTest(message=message), self.assertRaisesRegex(CsvInputError, message):
                analyze(io.StringIO(contents))
        with self.assertRaisesRegex(CsvInputError, "UTF-8"):
            analyze(io.TextIOWrapper(io.BytesIO(b"\xff"), encoding="utf-8-sig"))

    def test_cli_export_yes_and_no(self):
        command = [sys.executable, str(ROOT / "scripts" / "analyze.py"), str(FIXTURE)]
        with tempfile.TemporaryDirectory() as folder:
            output_file = Path(folder) / "results.csv"
            for choice in ("n", "y"):
                result = subprocess.run(command, input=choice + "\n", capture_output=True,
                                        text=True, cwd=folder, check=True)
                self.assertIn("3.06 / 5.00", result.stdout)
                self.assertIn("Export results to CSV? [y / n]", result.stdout)
                self.assertNotIn("@", result.stdout)
                self.assertEqual(output_file.exists(), choice == "y")
            expected = io.StringIO()
            with FIXTURE.open(encoding="utf-8") as stream:
                write_csv(expected, analyze(stream))
            self.assertEqual(output_file.read_text(), expected.getvalue())


if __name__ == "__main__":
    unittest.main()
