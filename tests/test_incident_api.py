"""Exercise public endpoints with independent clients and real multipart bodies."""

import io
from pathlib import Path
import unittest

from fastapi.testclient import TestClient

from packages.incident_analysis import analyze, write_csv
from services.api.main import app

FIXTURE = Path(__file__).resolve().parents[1] / "scripts" / "incidents-trackflow.csv"


class ApiTests(unittest.TestCase):
    def test_upload_and_export_match_shared_analysis(self):
        contents = FIXTURE.read_bytes()
        summary = analyze(io.StringIO(contents.decode()))
        output = io.StringIO()
        write_csv(output, summary)

        with TestClient(app) as client, TestClient(app) as other:
            export = "/api/incidents/results/export"
            self.assertEqual(client.get(export).status_code, 404)
            analysis = client.post("/api/incidents/analyze", files={"file": ("sample.csv", contents)})
            self.assertEqual(analysis.status_code, 200)
            self.assertEqual(analysis.json(), summary)
            self.assertIn("httponly", analysis.headers["set-cookie"].lower())

            response = client.get(export)
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.headers["content-type"].startswith("text/csv"))
            self.assertEqual(response.headers["content-disposition"], 'attachment; filename="results.csv"')
            self.assertEqual(response.text, output.getvalue())
            self.assertEqual(other.get(export).status_code, 404)

            for bad_file, detail in [(b"", "empty"), (b"wrong,header", "header"), (b"\xff", "UTF-8")]:
                bad = client.post("/api/incidents/analyze", files={"file": ("bad.csv", bad_file)})
                self.assertEqual(bad.status_code, 400)
                self.assertIn(detail, bad.json()["detail"])
                self.assertEqual(client.get(export).text, output.getvalue())

    def test_home_serves_backoffice_from_same_origin(self):
        with TestClient(app) as client:
            response = client.get("/")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.url.path, "/backoffice/")
            self.assertIn('aria-label="Backoffice menu"', response.text)


if __name__ == "__main__":
    unittest.main()
