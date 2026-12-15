"""Start and verify the local Keycloak, backend and MCP demo."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import secrets
import shlex
import socket
import sqlite3
import subprocess
import sys
import time
import uuid
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from fastmcp import Client
from mcp import MCPError

ROOT = Path(__file__).resolve().parents[1]
API = ROOT / "services/api"
MCP = ROOT / "mcps/incidents-inventory-mcp"
STATE = Path(os.environ.get("BRASALAND_MCP_DEMO_DIR", Path.home() / ".local/share/brasaland-mcp-demo")).expanduser().resolve()
CONFIG = STATE / "config.json"
DATABASE = STATE / "backend.sqlite"
AUDIT = STATE / "invocations.sqlite"
ISSUER = "http://localhost:8180/realms/brasaland-demo"
TOKEN_URL = f"{ISSUER}/protocol/openid-connect/token"
MCP_URL = "http://127.0.0.1:8100/mcp"
SCOPES = ("incidents:read", "incidents:write", "incidents:status", "inventory:read")
CLIENT_SCOPES = {"mcp-agent": SCOPES, "mcp-agent-readonly": ("incidents:read",)}
ACCEPTANCE_CASES = {
    "tools/list": "Cinco herramientas esperadas",
    "Esquema create_incident": (
        "Obligatorios: title, description, category, origin, branch; category: "
        "CUSTOMER_COMPLAINT, EQUIPMENT, SUPPLY, FOOD_QUALITY, STAFF"
    ),
    "create_incident": "Incidente único creado con estado open",
    "query_incident": "Devuelve el incidente creado",
    "update_incident_fields": "Actualiza el título del mismo incidente",
    "Transición ilegal": "isError y rechazo de open a resolved",
    "update_incident_status": "Cambia el mismo incidente a in_progress",
    "list_inventory_products": "Devuelve productos",
    "Inventario con quantity": "isError e invalid_input",
    "Scope insuficiente": "isError e insufficient_scope",
}


class DemoError(Exception):
    pass


def save_config(config: dict) -> None:
    serialized = json.dumps(config, indent=2) + "\n"
    if CONFIG.exists() and CONFIG.read_text() == serialized:
        return
    temp = CONFIG.with_suffix(".tmp")
    descriptor = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w") as output:
        output.write(serialized)
    os.replace(temp, CONFIG)
    CONFIG.chmod(0o600)


def copy_sqlite(source: Path, destination: Path) -> None:
    with sqlite3.connect(f"file:{source}?mode=ro", uri=True) as original:
        with sqlite3.connect(destination) as target:
            original.backup(target)


def load_config(create: bool = False) -> dict:
    if STATE.is_relative_to(ROOT):
        raise DemoError("La configuración de demo debe estar fuera del repositorio Git.")
    if CONFIG.exists():
        return json.loads(CONFIG.read_text())
    if not create:
        raise DemoError("No existe configuración de demo; ejecuta primero el comando de arranque.")
    STATE.mkdir(parents=True, mode=0o700, exist_ok=True)
    STATE.chmod(0o700)
    if DATABASE.exists():
        raise DemoError("Existe una base de demo sin configuración; no se modificarán sus credenciales.")

    previous_env = Path("/tmp/brasaland-mcp-demo/env")
    previous_db = Path("/tmp/brasaland-mcp-demo/backend.sqlite")
    previous = {}
    if previous_env.is_file() and previous_db.is_file():
        for line in previous_env.read_text().splitlines():
            parts = shlex.split(line)
            if len(parts) == 2 and parts[0] == "export" and "=" in parts[1]:
                key, value = parts[1].split("=", 1)
                previous[key] = value
        required = ("MCP_BACKEND_SERVICE_EMAIL", "MCP_BACKEND_SERVICE_PASSWORD", "SECRET_KEY")
        if not all(previous.get(key) for key in required):
            raise DemoError("La configuración temporal de demo está incompleta; no se migrará la base.")
        copy_sqlite(previous_db, DATABASE)
        print("SQLite temporal existente copiada al directorio persistente.")

    config = {
        "backend_email": previous.get("MCP_BACKEND_SERVICE_EMAIL", "mcp-demo@brasaland.local"),
        "backend_password": previous.get("MCP_BACKEND_SERVICE_PASSWORD") or secrets.token_urlsafe(32),
        "backend_secret_key": previous.get("SECRET_KEY") or secrets.token_urlsafe(32),
        "client_secrets": {},
    }
    old_audit = ROOT / "data/process/mcp-incidents-inventory/invocations.sqlite"
    if old_audit.is_file() and not AUDIT.exists():
        copy_sqlite(old_audit, AUDIT)
    save_config(config)
    return config


def wait_http(url: str, expected: set[int], name: str, process: subprocess.Popen | None = None) -> None:
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        if process and process.poll() is not None:
            raise DemoError(f"{name} terminó durante el arranque; revisa {STATE / (name.lower() + '.log')}.")
        try:
            if httpx.get(url, timeout=2, trust_env=False).status_code in expected:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.5)
    raise DemoError(f"{name} no respondió en el tiempo esperado.")


def docker(*args: str, capture: bool = False) -> str:
    result = subprocess.run(
        ["docker", "compose", *args], cwd=ROOT, check=True,
        stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
        stderr=subprocess.PIPE, text=True,
    )
    return result.stdout.strip() if capture else ""


def keycloak(config: dict) -> None:
    try:
        docker("up", "-d", "keycloak")
        wait_http("http://localhost:8180/realms/master/.well-known/openid-configuration", {200}, "Keycloak")
        username = docker("exec", "-T", "keycloak", "printenv", "KC_BOOTSTRAP_ADMIN_USERNAME", capture=True)
        password = docker("exec", "-T", "keycloak", "printenv", "KC_BOOTSTRAP_ADMIN_PASSWORD", capture=True)
        with httpx.Client(base_url="http://localhost:8180", timeout=10, trust_env=False) as client:
            response = client.post("/realms/master/protocol/openid-connect/token", data={
                "grant_type": "password", "client_id": "admin-cli", "username": username, "password": password,
            })
            response.raise_for_status()
            client.headers["Authorization"] = f"Bearer {response.json()['access_token']}"
            realm = client.get("/admin/realms/brasaland-demo")
            if realm.status_code == 404:
                client.post("/admin/realms", json={"realm": "brasaland-demo", "enabled": True}).raise_for_status()
                print("Realm de demo creado.")
            else:
                realm.raise_for_status()
            base = "/admin/realms/brasaland-demo"
            response = client.get(f"{base}/client-scopes")
            response.raise_for_status()
            scopes = {item["name"]: item["id"] for item in response.json()}
            for name in SCOPES:
                if name not in scopes:
                    client.post(f"{base}/client-scopes", json={
                        "name": name, "protocol": "openid-connect",
                        "attributes": {"include.in.token.scope": "true", "display.on.consent.screen": "false"},
                    }).raise_for_status()
            response = client.get(f"{base}/client-scopes")
            response.raise_for_status()
            scopes = {item["name"]: item["id"] for item in response.json()}
            response = client.get(f"{base}/clients", params={"max": 1000})
            response.raise_for_status()
            clients = {item["clientId"]: item["id"] for item in response.json()}
            if "incidents-inventory-mcp" not in clients:
                client.post(f"{base}/clients", json={
                    "clientId": "incidents-inventory-mcp", "protocol": "openid-connect", "bearerOnly": True,
                }).raise_for_status()
            for name, assigned_scopes in CLIENT_SCOPES.items():
                if name not in clients:
                    secret = config["client_secrets"].get(name) or secrets.token_urlsafe(32)
                    config["client_secrets"][name] = secret
                    save_config(config)
                    client.post(f"{base}/clients", json={
                        "clientId": name, "protocol": "openid-connect", "publicClient": False,
                        "serviceAccountsEnabled": True, "standardFlowEnabled": False, "secret": secret,
                    }).raise_for_status()
                    response = client.get(f"{base}/clients", params={"clientId": name})
                    response.raise_for_status()
                    clients[name] = response.json()[0]["id"]
                    print(f"Cliente {name} creado.")
                client_id = clients[name]
                response = client.get(f"{base}/clients/{client_id}/client-secret")
                response.raise_for_status()
                config["client_secrets"][name] = response.json()["value"]
                save_config(config)
                response = client.get(f"{base}/clients/{client_id}/default-client-scopes")
                response.raise_for_status()
                assigned = {item["name"] for item in response.json()}
                for scope in assigned_scopes:
                    if scope not in assigned:
                        client.put(f"{base}/clients/{client_id}/default-client-scopes/{scopes[scope]}").raise_for_status()
                response = client.get(f"{base}/clients/{client_id}/protocol-mappers/models")
                response.raise_for_status()
                has_audience = any(
                    mapper.get("protocolMapper") == "oidc-audience-mapper"
                    and mapper.get("config", {}).get("included.client.audience") == "incidents-inventory-mcp"
                    and mapper.get("config", {}).get("access.token.claim") == "true"
                    for mapper in response.json()
                )
                if not has_audience:
                    client.post(f"{base}/clients/{client_id}/protocol-mappers/models", json={
                        "name": "mcp-demo-audience", "protocol": "openid-connect", "protocolMapper": "oidc-audience-mapper",
                        "config": {"included.client.audience": "incidents-inventory-mcp", "access.token.claim": "true", "id.token.claim": "false"},
                    }).raise_for_status()
        print("Keycloak: realm y clientes disponibles.")
    except (subprocess.CalledProcessError, httpx.HTTPError, KeyError, ValueError) as error:
        raise DemoError("Keycloak: no se pudo iniciar o provisionar el realm de demo.") from error


def environment(config: dict) -> dict[str, str]:
    env = os.environ.copy()
    env.update({
        "DATABASE_URL": f"sqlite:///{DATABASE}",
        "SECRET_KEY": config["backend_secret_key"],
        "MCP_BACKEND_SERVICE_EMAIL": config["backend_email"],
        "MCP_BACKEND_SERVICE_PASSWORD": config["backend_password"],
        "MCP_BACKEND_BASE_URL": "http://127.0.0.1:8000/api/v1",
        "MCP_OIDC_ISSUER": ISSUER,
        "MCP_INVOCATIONS_DB_PATH": str(AUDIT),
        "AGENT_MCP_SERVER_URL": MCP_URL,
        "AGENT_MCP_TOKEN_URL": TOKEN_URL,
        "AGENT_MCP_CLIENT_ID": "mcp-agent",
        "AGENT_MCP_CLIENT_SECRET": config["client_secrets"]["mcp-agent"],
    })
    try:
        env["MCP_RESOURCE_URL"] = public_mcp_url()
    except DemoError:
        pass
    if env.get("DEBUG", "").lower() not in {"", "0", "1", "true", "false", "yes", "no", "on", "off", "y", "n", "t", "f"}:
        env.pop("DEBUG")
    return env


def initialize_database(env: dict[str, str]) -> None:
    code = (
        "from app.core.database import engine, init_db; "
        "from app.models import user_storage, profile_storage, password_reset_token_storage, supplier_storage, "
        "incident_storage, candidate_storage, allowed_email_storage, task_tracking_storage; "
        "modules = (user_storage, profile_storage, password_reset_token_storage, supplier_storage, "
        "incident_storage, candidate_storage, allowed_email_storage, task_tracking_storage); "
        "[module.metadata.create_all(engine) for module in modules]; init_db()"
    )
    python = str(API / ".venv/bin/python")
    try:
        for args in ([python, "-c", code], [python, "seed_mcp_service_account.py"], [python, "seed_inventory.py"]):
            subprocess.run(args, cwd=API, env=env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    except (OSError, subprocess.CalledProcessError) as error:
        raise DemoError("Backend: no se pudieron preparar la SQLite y los datos de demo.") from error


def port_open(port: int) -> bool:
    with socket.socket() as connection:
        connection.settimeout(0.3)
        return connection.connect_ex(("127.0.0.1", port)) == 0


def start_process(name: str, command: list[str], cwd: Path, env: dict[str, str], port: int, url: str, expected: set[int]) -> None:
    pid_file = STATE / f"{name}.pid"
    if port_open(port):
        try:
            pid = int(pid_file.read_text())
            process_env = Path(f"/proc/{pid}/environ").read_bytes().split(b"\0")
            marker = f"BRASALAND_MCP_DEMO_PROCESS={name}".encode()
            identity = f"BRASALAND_MCP_DEMO_STATE={STATE}".encode()
            if marker not in process_env or identity not in process_env:
                raise ValueError("unexpected process")
        except (OSError, ValueError):
            raise DemoError(f"{name}: puerto {port} ocupado por un proceso que no pertenece a esta demo.") from None
        wait_http(url, expected, name)
        print(f"{name}: ya estaba en marcha.")
        return
    process_env = {**env, "BRASALAND_MCP_DEMO_PROCESS": name, "BRASALAND_MCP_DEMO_STATE": str(STATE)}
    with (STATE / f"{name.lower()}.log").open("a") as log:
        process = subprocess.Popen(command, cwd=cwd, env=process_env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    pid_file.write_text(str(process.pid))
    wait_http(url, expected, name, process)
    print(f"{name}: listo.")


def token(config: dict, client_id: str = "mcp-agent") -> str:
    try:
        response = httpx.post(TOKEN_URL, data={
            "grant_type": "client_credentials", "client_id": client_id,
            "client_secret": config["client_secrets"][client_id],
        }, timeout=10, trust_env=False)
        response.raise_for_status()
        return response.json()["access_token"]
    except (httpx.HTTPError, KeyError, ValueError) as error:
        raise DemoError(f"Keycloak: no se pudo obtener un token de {client_id}.") from error


async def check_mcp(access_token: str) -> None:
    try:
        async with Client(MCP_URL, auth=access_token, timeout=10) as client:
            tools = await client.list_tools()
            expected = {"create_incident", "update_incident_fields", "update_incident_status", "query_incident", "list_inventory_products"}
            if {tool.name for tool in tools} != expected:
                raise DemoError("MCP tools/list: no se publican las cinco herramientas esperadas.")
            print("MCP tools/list: cinco herramientas disponibles.")
            result = await client.call_tool("list_inventory_products", {}, raise_on_error=False)
            data = result.structured_content or {}
            if result.is_error or data.get("outcome") != "found" or not data.get("products"):
                raise DemoError("MCP list_inventory_products: no se pudo obtener el inventario del backend.")
            print(f"MCP list_inventory_products: {len(data['products'])} productos disponibles.")
    except DemoError:
        raise
    except Exception as error:
        raise DemoError("MCP: falló la conexión o la autenticación durante la comprobación HTTP.") from error


def check_local(config: dict) -> None:
    try:
        response = httpx.get("http://127.0.0.1:8000/health", timeout=5, trust_env=False)
        response.raise_for_status()
    except httpx.HTTPError as error:
        raise DemoError("Backend: el servicio no responde en el puerto 8000.") from error
    print("Backend: disponible.")
    access_token = token(config)
    print("Keycloak: token temporal obtenido.")
    asyncio.run(check_mcp(access_token))


def public_mcp_url() -> str:
    name = os.environ.get("CODESPACE_NAME")
    domain = os.environ.get("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN")
    if not name or not domain:
        raise DemoError("Se necesita un Codespace con el puerto 8100 público.")
    if not re.fullmatch(r"[a-zA-Z0-9-]+", name) or not re.fullmatch(r"[a-zA-Z0-9.-]+", domain):
        raise DemoError("La configuración de URL de Codespaces no es válida.")
    return f"https://{name}-8100.{domain}/mcp"


class AcceptanceReport:
    def __init__(self) -> None:
        self.rows: list[tuple[str, str, str, bool]] = []

    def add(self, case: str, expected: str, observed: str, passed: bool) -> None:
        self.rows.append((case, expected, observed, passed))

    def print(self) -> bool:
        print("### Prueba HTTP automatizada de aceptación MCP\n")
        print("| Caso | Resultado esperado | Resultado observado | Estado |")
        print("|---|---|---|---|")
        for case, expected, observed, passed in self.rows:
            fields = (case, expected, observed, "PASS" if passed else "FAIL")
            print("| " + " | ".join(field.replace("|", "\\|").replace("\n", " ") for field in fields) + " |")
        return all(row[3] for row in self.rows)


def verify_schema(tools: list) -> tuple[bool, str]:
    create = next((tool for tool in tools if tool.name == "create_incident"), None)
    if create is None:
        return False, "create_incident no publicado"
    schema = create.input_schema
    expected_required = {"title", "description", "category", "origin", "branch"}
    expected_categories = {"CUSTOMER_COMPLAINT", "EQUIPMENT", "SUPPLY", "FOOD_QUALITY", "STAFF"}
    properties = schema.get("properties", {})
    category = properties.get("category", {})
    required_ok = set(schema.get("required", [])) == expected_required and expected_required <= properties.keys()
    category_ok = category.get("type") == "string" and set(category.get("enum", [])) == expected_categories
    return required_ok and category_ok, (
        f"Campos obligatorios: {'correctos' if required_ok else 'incorrectos'}; "
        f"category: {'enum correcto' if category_ok else 'enum incorrecto'}"
    )


async def check_challenge(url: str, report: AcceptanceReport) -> None:
    expected = "401 y URL resource_metadata anunciada"
    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=False) as http:
            response = await http.post(url, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
                                       headers={"Accept": "application/json, text/event-stream"})
            challenge = response.headers.get("www-authenticate", "")
            report.add("Sin token", "HTTP 401", f"HTTP {response.status_code}", response.status_code == 401)
            match = re.search(r'\bresource_metadata\s*=\s*"([^"]+)"', challenge, re.IGNORECASE)
            if not challenge or not re.search(r"\bBearer\b", challenge, re.IGNORECASE) or not match:
                report.add("Protected Resource Metadata", expected, "Falta WWW-Authenticate Bearer con resource_metadata", False)
                return
            metadata_url = match.group(1)
            target = urlsplit(metadata_url)
            origin = urlsplit(url)
            if (target.scheme, target.netloc) != (origin.scheme, origin.netloc):
                report.add("Protected Resource Metadata", expected, "URL anunciada fuera del origen público", False)
                return
            metadata = await http.get(metadata_url)
            if metadata.status_code != 200:
                report.add("Protected Resource Metadata", "Metadata HTTP 200 válida", f"HTTP {metadata.status_code}", False)
                return
            body = metadata.json()
            valid = isinstance(body, dict) and body.get("resource") == url and (
                isinstance(body.get("authorization_servers"), list) and bool(body["authorization_servers"])
            )
            report.add("Protected Resource Metadata", "Metadata HTTP 200 para el recurso público",
                       "Documento válido" if valid else "Documento incompleto o recurso distinto", valid)
    except (httpx.HTTPError, ValueError) as error:
        if not any(row[0] == "Sin token" for row in report.rows):
            report.add("Sin token", "HTTP 401", f"Error de conexión: {type(error).__name__}", False)
        report.add("Protected Resource Metadata", expected, f"Error: {type(error).__name__}", False)


async def check_invalid_token(url: str, report: AcceptanceReport) -> None:
    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=False) as http:
            response = await http.post(
                url, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
                headers={"Accept": "application/json, text/event-stream", "Authorization": "Bearer invalid-demo-token"},
            )
        report.add("Token inválido", "HTTP 401", f"HTTP {response.status_code}", response.status_code == 401)
    except httpx.HTTPError as error:
        report.add("Token inválido", "HTTP 401", f"Error de conexión: {type(error).__name__}", False)


async def check_public_tools(url: str, access_token: str, readonly_token: str, report: AcceptanceReport) -> None:
    def add(case: str, observed: str, passed: bool) -> None:
        report.add(case, ACCEPTANCE_CASES[case], observed, passed)

    try:
        async with Client(url, auth=access_token, timeout=15) as client:
            tools = await client.list_tools()
            expected_tools = {"create_incident", "update_incident_fields", "update_incident_status",
                              "query_incident", "list_inventory_products"}
            names = {tool.name for tool in tools}
            add("tools/list", f"{len(names)} herramientas; nombres {'correctos' if names == expected_tools else 'incorrectos'}",
                names == expected_tools and len(tools) == len(expected_tools))
            schema_ok, schema_observed = verify_schema(tools)
            add("Esquema create_incident", schema_observed, schema_ok)

            title = f"MCP acceptance {uuid.uuid4()}"
            created = await client.call_tool("create_incident", {
                "title": title, "description": "Automated HTTP acceptance test",
                "category": "EQUIPMENT", "origin": "branch", "branch": "MCP demo",
            }, raise_on_error=False)
            data = created.structured_content or {}
            incident = data.get("incident") or {}
            incident_id = incident.get("id")
            try:
                valid_id = isinstance(incident_id, str) and uuid.UUID(incident_id).version == 4
            except ValueError:
                valid_id = False
            created_ok = not created.is_error and data.get("outcome") == "found" and valid_id and (
                incident.get("status") == "open" and incident.get("title") == title
            )
            add("create_incident", "Creado con UUID v4 y estado open" if created_ok else "Respuesta de creación incorrecta",
                created_ok)

            if created_ok:
                result = await client.call_tool("query_incident", {"ticket_id": incident_id}, raise_on_error=False)
                data = result.structured_content or {}
                ticket = data.get("ticket") or {}
                ok = not result.is_error and data.get("outcome") == "found" and ticket.get("id") == incident_id and ticket.get("title") == title
                add("query_incident", "Incidente creado encontrado" if ok else "Consulta incorrecta", ok)

                edited_title = f"{title} edited"
                result = await client.call_tool("update_incident_fields", {
                    "incident_id": incident_id, "title": edited_title,
                }, raise_on_error=False)
                data = result.structured_content or {}
                incident = data.get("incident") or {}
                ok = not result.is_error and data.get("outcome") == "found" and incident.get("id") == incident_id and incident.get("title") == edited_title
                add("update_incident_fields", "Título actualizado" if ok else "Edición incorrecta", ok)

                result = await client.call_tool("update_incident_status", {
                    "incident_id": incident_id, "status": "resolved",
                }, raise_on_error=False)
                data = result.structured_content or {}
                message = data.get("error_message")
                illegal_is_error = bool(result.is_error)
                rejected = data.get("outcome") == "error" and isinstance(message, str) and "Cannot transition" in message
                result = await client.call_tool("query_incident", {"ticket_id": incident_id}, raise_on_error=False)
                ticket = (result.structured_content or {}).get("ticket") or {}
                still_open = not result.is_error and ticket.get("id") == incident_id and ticket.get("status") == "open"
                ok = result.is_error is False and rejected and still_open and illegal_is_error
                observed = (
                    "isError, rechazo conservado y el incidente sigue open" if ok
                    else "Transición rechazada, pero falta isError" if rejected and not illegal_is_error
                    else "El incidente no sigue open tras el rechazo" if rejected and illegal_is_error
                    else "Rechazo incorrecto"
                )
                add("Transición ilegal", observed, ok)

                result = await client.call_tool("update_incident_status", {
                    "incident_id": incident_id, "status": "in_progress",
                }, raise_on_error=False)
                data = result.structured_content or {}
                incident = data.get("incident") or {}
                ok = not result.is_error and data.get("outcome") == "found" and incident.get("id") == incident_id and incident.get("status") == "in_progress"
                add("update_incident_status", "Estado in_progress" if ok else "Cambio de estado incorrecto", ok)
            else:
                for case in ("query_incident", "update_incident_fields", "Transición ilegal", "update_incident_status"):
                    add(case, "No ejecutado: creación fallida", False)

            result = await client.call_tool("list_inventory_products", {}, raise_on_error=False)
            data = result.structured_content or {}
            products = data.get("products")
            ok = not result.is_error and data.get("outcome") == "found" and isinstance(products, list) and bool(products)
            add("list_inventory_products", f"{len(products)} productos" if ok else "Inventario incorrecto", ok)

            result = await client.call_tool("list_inventory_products", {"quantity": 5}, raise_on_error=False)
            data = result.structured_content or {}
            detail = data.get("detail", [])
            ok = result.is_error and data.get("error") == "invalid_input" and isinstance(detail, list) and any(
                isinstance(item, dict) and "quantity" in item.get("loc", []) for item in detail
            )
            add("Inventario con quantity", "isError: invalid_input para quantity" if ok else "Rechazo incorrecto", ok)

        async with Client(url, auth=readonly_token, timeout=15) as client:
            result = await client.call_tool("update_incident_status", {
                "incident_id": incident_id or "test", "status": "in_progress",
            }, raise_on_error=False)
            data = result.structured_content or {}
            ok = result.is_error and data.get("error") == "insufficient_scope" and data.get("required_scopes") == ["incidents:status"]
            add("Scope insuficiente", "isError: insufficient_scope" if ok else "Rechazo incorrecto", ok)
    except (httpx.HTTPError, MCPError, ValueError, RuntimeError, KeyError, TypeError) as error:
        completed = {row[0] for row in report.rows}
        for case in ACCEPTANCE_CASES:
            if case not in completed:
                add(case, f"No completado: {type(error).__name__}", False)


async def check_public(url: str, config: dict, report: AcceptanceReport) -> None:
    await check_challenge(url, report)
    await check_invalid_token(url, report)
    try:
        access_token = token(config)
        readonly_token = token(config, "mcp-agent-readonly")
    except DemoError:
        report.add("Tokens de demo", "Dos tokens de Keycloak", "No se pudieron obtener", False)
        for case, expected in ACCEPTANCE_CASES.items():
            report.add(case, expected, "No ejecutado: tokens no disponibles", False)
        return
    await check_public_tools(url, access_token, readonly_token, report)


def start() -> None:
    os.umask(0o077)
    config = load_config(create=True)
    keycloak(config)
    env = environment(config)
    initialize_database(env)
    start_process("Backend", [str(API / ".venv/bin/python"), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"], API, env, 8000, "http://127.0.0.1:8000/health", {200})
    try:
        response = httpx.post("http://127.0.0.1:8000/api/v1/auth/login", json={"email": config["backend_email"], "password": config["backend_password"]}, timeout=5, trust_env=False)
        response.raise_for_status()
    except httpx.HTTPError as error:
        raise DemoError("Backend: las credenciales de la cuenta de servicio no funcionan; no se modificaron.") from error
    start_process("MCP", [str(MCP / ".venv/bin/python"), "server.py"], MCP, env, 8100, "http://127.0.0.1:8100/mcp", {401, 405})
    check_local(config)


def main() -> int:
    parser = argparse.ArgumentParser(description="Arranque y comprobación de la demo MCP en Codespaces")
    parser.add_argument("action", choices=("start", "check"))
    args = parser.parse_args()
    try:
        if args.action == "start":
            start()
        else:
            report = AcceptanceReport()
            asyncio.run(check_public(public_mcp_url(), load_config(), report))
            return 0 if report.print() else 1
        return 0
    except (DemoError, OSError, ValueError, json.JSONDecodeError) as error:
        print(f"Error de demo: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())