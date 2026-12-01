# TrackFlow Incident Analyzer API

Run from the repository root with Python 3.11 or newer.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r services/api/requirements.txt
python -m uvicorn services.api.main:app --host 127.0.0.1 --port 8000
```

Open [TrackFlow Backoffice](http://127.0.0.1:8000/backoffice/) or [API docs](http://127.0.0.1:8000/docs).
Use the default single worker. Successful analyses and exports share a browser
session. Results expire after an hour or when the process restarts. Deploy the
service only within an access-controlled internal environment.

- `POST /api/incidents/analyze` accepts a multipart `file` field with a UTF-8
  TrackFlow CSV and returns the aggregate report. An unreadable CSV returns
  `400`. Invalid rows within a readable CSV appear in the aggregate reasons.
- `GET /api/incidents/results/export` downloads `results.csv` for the latest
  successful analysis in the current session. It returns `404` when the
  session has no result.

Run the script and tests from the repository root.

```sh
python scripts/analyze.py scripts/incidents-trackflow.csv
python -m pip install httpx2==2.17.0
python -m unittest discover -s tests -v
```

The repository fixture is synthetic and matches the briefing metrics. For
local comparison with the official fixture, set `TRACKFLOW_OFFICIAL_FIXTURE`
to its local path when running the tests.
