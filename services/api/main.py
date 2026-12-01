"""Same-origin TrackFlow backoffice and incident analysis API."""

from collections import OrderedDict
from io import StringIO, TextIOWrapper
from pathlib import Path
from secrets import token_urlsafe
from threading import Lock
from time import monotonic

from fastapi import FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from packages.incident_analysis import CsvInputError, analyze, write_csv

BACKOFFICE = Path(__file__).resolve().parents[2] / "uis" / "backoffice"
SESSION_COOKIE = "trackflow_incidents"
SESSION_TTL = 60 * 60
MAX_SESSIONS = 256
MAX_UPLOAD_BYTES = 512 * 1024 * 1024

app = FastAPI(title="TrackFlow Incident Analyzer")
sessions = OrderedDict()
sessions_lock = Lock()


def prune_sessions(now):
    while sessions and next(iter(sessions.values()))[0] <= now:
        sessions.popitem(last=False)


@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse("/backoffice/")


@app.post("/api/incidents/analyze")
def analyze_upload(request: Request, response: Response, file: UploadFile = File(...)):
    try:
        if file.size is not None and file.size > MAX_UPLOAD_BYTES:
            raise HTTPException(413, "The CSV exceeds the 512 MiB upload limit.")
        with TextIOWrapper(file.file, encoding="utf-8-sig", newline="") as stream:
            summary = analyze(stream)
    except CsvInputError as error:
        raise HTTPException(400, str(error)) from None

    now = monotonic()
    with sessions_lock:
        prune_sessions(now)
        token = request.cookies.get(SESSION_COOKIE)
        if token not in sessions:
            token = token_urlsafe(32)
        sessions[token] = (now + SESSION_TTL, summary)
        sessions.move_to_end(token)
        if len(sessions) > MAX_SESSIONS:
            sessions.popitem(last=False)

    response.headers["Cache-Control"] = "no-store"
    response.set_cookie(
        SESSION_COOKIE, token, max_age=SESSION_TTL, httponly=True,
        samesite="strict", secure=request.url.scheme == "https",
        path="/api/incidents",
    )
    return summary


@app.get("/api/incidents/results/export")
def export_results(request: Request):
    with sessions_lock:
        prune_sessions(monotonic())
        entry = sessions.get(request.cookies.get(SESSION_COOKIE))
    if entry is None:
        raise HTTPException(404, "Analyze a CSV before downloading results.")

    output = StringIO()
    write_csv(output, entry[1])
    return Response(
        output.getvalue(),
        media_type="text/csv",
        headers={
            "Content-Disposition": 'attachment; filename="results.csv"',
            "Cache-Control": "no-store",
        },
    )


app.mount("/backoffice", StaticFiles(directory=BACKOFFICE, html=True), name="backoffice")
