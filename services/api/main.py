from services.reporting.routes import router as reporting_router, tasks_router
from services.routers.inventory import router as inventory_router
import logging
import os
from time import perf_counter
from contextlib import asynccontextmanager

from pydantic import BaseModel
from fastapi import Depends, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.requests import Request

from services.api import database
from services.database import create_db_and_tables
from services.api.auth.security import get_current_user
from services.api.routes.auth import router as auth_router
from services.api.routes.users import router as users_router
from services.api.routes.profiles import router as profiles_router
from services.api.routes.suppliers import router as suppliers_router
from services.api.routes.incidents import router as incidents_router

from services.api.routes.telemetry import router as telemetry_router
from services.product_cache import product_cache
from services.celery_app import celery_app

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    product_cache.clear()
    if os.getenv('DATABASE_URL'):
        create_db_and_tables()
    _ = celery_app.producer_pool, celery_app.backend
    yield
    product_cache.clear()
    database.close_db()


app = FastAPI(
    title="Brasaland API - Gestor de Incidencias",
    lifespan=lifespan,
)


@app.middleware("http")
async def add_timing_header(request: Request, call_next):
    started = perf_counter()
    response = await call_next(request)
    duration_ms = (perf_counter() - started) * 1000
    response.headers["Server-Timing"] = f"app;dur={duration_ms:.3f}"
    return response


@app.exception_handler(RequestValidationError)
async def handle_request_validation_error(
    request: Request,
    exc: RequestValidationError,
):
    errors = []
    for error in exc.errors():
        location = error.get("loc", ())
        errors.append({
            "loc": list(location),
            "msg": "El valor enviado no es válido.",
            "type": "value_error",
        })

    return JSONResponse(
        status_code=422,
        content={"detail": errors},
    )


@app.exception_handler(Exception)
async def handle_unexpected_error(
    request: Request,
    exc: Exception,
):
    logger.error("Unhandled API exception (%s)", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={
            "detail": {
                "code": "internal_error",
                "message": "Se produjo un error interno.",
            }
        },
    )


# Autenticacion y usuarios
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(profiles_router)


# Proveedores protegidos con JWT
app.include_router(
    suppliers_router,
    prefix="/suppliers",
    dependencies=[Depends(get_current_user)],
)


# Rutas compatibles con el frontend
app.include_router(
    suppliers_router,
    prefix="/api/suppliers",
    dependencies=[Depends(get_current_user)],
    include_in_schema=False,
)


# Gestor de incidencias de Brasaland
app.include_router(
    incidents_router,
    prefix="/api/incidents",
)


class RootResponse(BaseModel):
    message: str
    suppliers: str
    incidents: str
    docs: str


@app.get("/", response_model=RootResponse)
def root():
    return {
        "message": "Brasaland API",
        "suppliers": "/suppliers",
        "incidents": "/api/incidents",
        "docs": "/docs",
    }


# Inventario Brasaland - Hito 5

app.include_router(inventory_router)

app.include_router(telemetry_router)

app.include_router(reporting_router)
app.include_router(tasks_router)


from services.routers.knowledge import router as knowledge_router
app.include_router(knowledge_router)


# Agente de soporte LangGraph
from services.agent.routes import router as agent_router

app.include_router(agent_router)
