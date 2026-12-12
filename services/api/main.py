import json
import logging
import time
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from scripts.analyze import analyzeCsv
from services.api.analysis_models import AnalysisResult
from services.api.errors import register_error_handlers
from services.api.routes.auth import router as auth_router
from services.api.routes.incidents import router as incidents_router
from services.api.routes.profiles import router as profiles_router
from services.api.routes.suppliers import router as suppliers_router
from services.api.routes.users import router as users_router
from services.api.security import get_current_user
from services.api.user_models import MessageResponse
from services.database import create_db_and_tables
from services import direct_stock_edit, telemetry
from services.routers.inventory import router as inventory_router
from services.routers.knowledge import router as knowledge_router
from services.routers.telemetry import router as telemetry_router
from services.reporting import router as reporting_router
from services.tasks.router import router as tasks_router, warm_up_task_queue
import tempfile
import csv, io
import os
from fastapi.responses import Response


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Dos bases de datos: TinyDB (usuarios y autenticación) ya está abierta al importar
    # services/database.py; aquí se crean en Supabase las tablas de inventario que falten.
    create_db_and_tables()
    # Cola de tareas (hito 22): abre ya las conexiones con Redis para que el primer 202 no las
    # pague. Solo conecta; FastAPI no programa ni ejecuta tareas (eso es del worker de Celery).
    warm_up_task_queue()
    yield


app = FastAPI(lifespan=lifespan)

# =========================================================
# TIMING: cuánto tarda cada petición
# =========================================================

# Uvicorn solo configura sus propios loggers: sin un handler, nuestros INFO no llegarían a
# la consola. El handler va en el logger padre "api", que comparten el middleware de tiempos
# (api.timing) y la caché (api.cache: HIT / MISS / INVALIDATE). El formato imita al de
# uvicorn para que se lean juntos.
_api_logger = logging.getLogger("api")
if not _api_logger.handlers:
    _api_handler = logging.StreamHandler()
    _api_handler.setFormatter(logging.Formatter("%(levelname)s:     [%(name)s] %(message)s"))
    _api_logger.addHandler(_api_handler)
    _api_logger.setLevel(logging.INFO)
    _api_logger.propagate = False

logger = logging.getLogger("api.timing")


@app.middleware("http")
async def timing_middleware(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration = (time.perf_counter() - start) * 1000  # ms
    logger.info(f"{request.method} {request.url.path} → {response.status_code} | {duration:.1f}ms")
    return response


# =========================================================
# TELEMETRÍA: correlación e intentos de fijar stock
# =========================================================


@app.middleware("http")
async def telemetry_middleware(request: Request, call_next):
    # El backoffice manda X-Request-Id (una por llamada) y X-Session-Id (su sesión): los
    # eventos que emita la API durante esta petición llevan los mismos, y X-Request-Id vuelve
    # en la respuesta para poder cruzar el evento del navegador con el log del servidor.
    request_id = telemetry.bind_request(request.headers.get("x-request-id"), request.headers.get("x-session-id"))
    # Caso (a) de direct_stock_edit_rejected: el cuerpo se lee antes de que la ruta responda
    # (solo en PUT/PATCH/DELETE bajo /inventory, que nunca llegan a un endpoint).
    edit_body = None
    if request.method in direct_stock_edit.EDIT_METHODS and request.url.path.startswith("/inventory/"):
        try:
            edit_body = json.loads(await request.body() or b"{}")
        except ValueError:
            edit_body = {}
    response = await call_next(request)
    if edit_body is not None and direct_stock_edit.is_method_attempt(request.method, request.url.path, response.status_code):
        await direct_stock_edit.capture(request, edit_body, "method_not_allowed", [])
    response.headers["X-Request-Id"] = request_id
    return response


# Respuestas de error comunes: 500 genérico en JSON y errores de validación.
register_error_handlers(app)

codespace_name = os.getenv("CODESPACE_NAME")
codespace_domain = os.getenv("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN")
# 3001: backoffice (app Next.js de uis/backoffice, con el Talent Pipeline). La web pública
# (3000) no llama a la API.
default_cors_origins = [
    "http://localhost:3001",
    "http://127.0.0.1:3001",
]

if codespace_name and codespace_domain:
    default_cors_origins += [
        f"https://{codespace_name}-3001.{codespace_domain}",
    ]

cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "BACKOFFICE_CORS_ORIGINS",
        ",".join(default_cors_origins),
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    # Para que el backoffice pueda leer el id de correlación de la respuesta.
    expose_headers=["X-Request-Id"],
)

app.include_router(auth_router, prefix="/auth")
app.include_router(users_router, prefix="/users")
app.include_router(profiles_router, prefix="/profiles")
# Todas las rutas de /suppliers requieren un JWT válido (la dependencia está en el router).
app.include_router(suppliers_router, prefix="/suppliers")
# Gestor de incidencias (CONTEXT-8): CRUD, resumen y capa semántica. También con JWT.
app.include_router(incidents_router, prefix="/api/incidents")
# Inventario (CONTEXT-9): SKUs y movimientos de stock en Supabase. El router ya lleva su
# prefijo /inventory y exige JWT en todas sus rutas.
app.include_router(inventory_router)
# Telemetría (hito 15): stub que recibe los lotes del backoffice. Sin JWT (ver el router).
app.include_router(telemetry_router)
# Reporting de negocio (hito 19): KPIs semanales por almacén y cliente y corridas del pipeline
# (data/pipelines/). Módulo propio, separado de la telemetría; JWT en todas sus rutas.
app.include_router(reporting_router)
# Cola de tareas (hito 22): estado de las tareas encoladas en Celery (GET /tasks/{task_id}). JWT.
app.include_router(tasks_router)
# Asistente RAG (hito 24, CONTEXT-14): POST /knowledge/query para account managers. JWT.
app.include_router(knowledge_router)

last_analysis = None

@app.get("/", response_model=MessageResponse)
def read_root():
    return {"message": "Bienvenid@ a la API de análisis de incidentes"}

# =========================================================
# ENDPOINTS
# =========================================================


# =========================================================
# Este fragmento recibe el archivo subido por la API y lee su contenido de forma asíncrona. 
# Como analyzeCSV necesita una ruta a un archivo físico y no puede trabajar directamente con el objeto subido, c
# reamos un archivo temporal en disco y escribimos en él los bytes leídos. Después obtenemos la ruta de ese archivo temporal 
# y se la pasamos a analyzeCSV para que haga el análisis y nos devuelva los resultados. 
# En el fondo es un pequeño puente entre cómo FastAPI entrega archivos y cómo tu analizador sabe trabajar.
# =========================================================


@app.post("/analyze", response_model=AnalysisResult, dependencies=[Depends(get_current_user)])
async def analyze_incidents(file: UploadFile = File(...)):
    contents = await file.read()
    with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as tmp:
        tmp.write(contents)
        tmp_path = tmp.name

    try:
        results = analyzeCsv(tmp_path)
    except (UnicodeDecodeError, csv.Error):
        # El archivo no es un CSV legible: es un problema de la petición, no del servidor.
        raise HTTPException(
            status_code=400,
            detail="El archivo no es un CSV válido codificado en UTF-8.",
        )
    finally:
        # La copia temporal contiene datos de clientes: se borra siempre, también si falla.
        os.unlink(tmp_path)

    global last_analysis
    last_analysis = results
    return results

# Devuelve un archivo CSV, no JSON: no lleva response_model, pero `responses` lo documenta
# como text/csv en /docs.
@app.get(
    "/api/incidents/results/export",
    response_class=Response,
    responses={200: {"description": "Último análisis como CSV (metric,value).", "content": {"text/csv": {}}}},
    dependencies=[Depends(get_current_user)],
)
def export_results():

    if last_analysis is None:
        raise HTTPException(status_code=404, detail="No existe ningún análisis")

    # Creamos un archivo de texto en memoria
    salida = io.StringIO()
    writer = csv.writer(salida)

    # Cabecera
    writer.writerow(["metric", "value"])

    # Totales
    writer.writerow(["valid_rows", last_analysis["valid"]])
    writer.writerow(["invalid_rows", last_analysis["invalid"]])

    # Categorías
    for category, count in last_analysis["categories"].items():
        writer.writerow([f"category_{category}", count])

    # Estados
    for status, count in last_analysis["statuses"].items():
        writer.writerow([f"status_{status}", count])

    # Satisfacción
    writer.writerow([
        "average_satisfaction",
        f"{last_analysis['media_satisfaccion']:.2f}"
    ])

    # Extraemos el contenido CSV que hemos construido en memoria
    csv_content = salida.getvalue()

    # Devolvemos una respuesta HTTP que el navegador interpreta como archivo CSV
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=results.csv"
        }
    )