from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from database import SupplierDirectory, database_path
from routes.suppliers import router


BACKOFFICE = Path(__file__).resolve().parents[2] / "uis" / "backoffice"


def create_app(path: Path | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        with SupplierDirectory(path or database_path()) as directory:
            directory.seed()
            app.state.supplier_directory = directory
            yield

    app = FastAPI(
        title="TrackFlow Supplier Directory",
        description="Browse and manage TrackFlow procurement suppliers.",
        lifespan=lifespan,
    )
    app.include_router(router)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_: Request, error: RequestValidationError):
        # An invalid input can be non-finite and cannot be echoed as JSON.
        detail = [
            {field: item[field] for field in ("loc", "msg", "type")}
            for item in error.errors()
        ]
        return JSONResponse(status_code=422, content={"detail": detail})

    @app.get("/", include_in_schema=False)
    def home():
        return RedirectResponse("/backoffice/")

    app.mount("/backoffice", StaticFiles(directory=BACKOFFICE, html=True), name="backoffice")
    return app


app = create_app()
