# Auditoría de serialización del backend — Brasaland

## Objetivo

Garantizar contratos de respuesta explícitos mediante Pydantic,
evitar la exposición de credenciales y mantener la compatibilidad
con los consumidores del frontend.

## Inventario de endpoints

| Método | Ruta | Estado original | Esquema final |
|---|---|---|---|
| GET | / | Sin serializar | RootResponse |
| POST | /auth/login | Serializado | TokenResponse |
| GET | /auth/me | Serializado | CurrentUserResponse |
| POST | /auth/forgot-password | Sin serializar | MessageResponse |
| POST | /auth/reset-password | Sin serializar | MessageResponse |
| POST | /auth/change-password | Sin serializar | MessageResponse |
| POST | /users | Parcial | UserRegistrationResponse |
| GET | /users | Serializado | list[UserPublic] |
| GET | /users/{user_id} | Serializado | UserPublic |
| PUT | /users/{user_id} | Serializado | UserPublic |
| DELETE | /users/{user_id} | Sin cuerpo | None (204) |
| GET | /profiles/me | Serializado | Profile |
| PUT | /profiles/me | Serializado | Profile |
| POST | /api/incidents | Serializado | Incident |
| GET | /api/incidents | Serializado | list[Incident] |
| GET | /api/incidents/summary | Sin serializar | IncidentSummaryResponse |
| GET | /api/incidents/{incident_id} | Serializado | Incident |
| PATCH | /api/incidents/{incident_id}/status | Serializado | Incident |
| POST | /suppliers | Serializado | Supplier |
| GET | /suppliers | Serializado | list[Supplier] |
| GET | /suppliers/{supplier_id} | Serializado | Supplier |
| PATCH | /suppliers/{supplier_id}/rate | Serializado | Supplier |
| PATCH | /suppliers/{supplier_id}/status | Serializado | Supplier |
| DELETE | /suppliers/{supplier_id} | Sin cuerpo | None (204) |
| POST | /api/suppliers | Serializado | Supplier |
| GET | /api/suppliers | Serializado | list[Supplier] |
| GET | /api/suppliers/{supplier_id} | Serializado | Supplier |
| PATCH | /api/suppliers/{supplier_id}/rate | Serializado | Supplier |
| PATCH | /api/suppliers/{supplier_id}/status | Serializado | Supplier |
| DELETE | /api/suppliers/{supplier_id} | Sin cuerpo | None (204) |
| POST | /telemetry/events | Sin serializar | TelemetryBatchResponse |
| GET | /telemetry/report | Sin serializar | TelemetryReportResponse |
| GET | /inventory/products | Serializado | list[IngredientResponse] |
| GET | /inventory/products/{id} | Serializado | IngredientResponse |
| POST | /inventory/products | Serializado | IngredientResponse |
| GET | /inventory/products/{id}/locations/{location_id}/stock | Sin serializar | LocalStockResponse |
| PATCH | /inventory/products/{id}/locations/{location_id}/stock | Rechazo 403 | None |
| POST | /inventory/orders/inbound | Serializado | IngredientEntryResponse |
| POST | /inventory/orders/outbound | Serializado | IngredientExitResponse |
| GET | /inventory/orders | Serializado | list[OrderResponse] |
| GET | /reporting/weekly-location-performance | Sin serializar | WeeklyPerformanceResponse |
| GET | /reporting/pipeline-runs/latest | Sin serializar | PipelineRunResponse |
| POST | /reporting/pipeline-runs | Sin serializar | PipelineRunResponse |

## Cambios realizados

- RootResponse: message, suppliers, incidents y docs.
- MessageResponse: exclusivamente message.
- Registro: id, is_active, role y created_at, sin email ni credenciales.
- Resumen de incidencias: total y agrupaciones por estado,
  categoría, origen y local.
- Telemetría: received, stored y rejected.
- Informe técnico: periodo y métricas tipadas de eventos,
  errores y latencia.
- Stock local: product_id, location_id, country, unit y current_stock.
- Reporting: métricas de negocio y metadatos de ejecución,
  excluyendo source_hash.
- DELETE: respuesta 204 sin contenido.
- PATCH de stock: mantiene el rechazo de edición directa.

## Seguridad y decisiones de diseño

Las contraseñas y sus hashes permanecen fuera de los esquemas
públicos. El login conserva el token de acceso necesario para
la autenticación y el identificador seudónimo de telemetría.

El email del usuario autenticado se conserva en las consultas
autorizadas. El registro y la recuperación no lo devuelven.

Se mantienen esquemas de entrada separados de los de salida.

Las relaciones de inventario se representan mediante identificadores
y proyecciones planas, evitando objetos anidados innecesarios.

Se conservan los campos user_uuid, contact_email, supplier_key,
baseline_unit_cost y variance_pct porque tienen consumidores
identificados en el frontend y la telemetría.

## Verificación automatizada

Comando: python -m pytest -q

- Tests aprobados: 197.
- Tests fallidos: 0.
- Advertencias: 1.
- Cobertura: 91,22 %.
- Cobertura mínima requerida: 70 %.

Los tests de registro se han adaptado al nuevo contrato de
respuesta, manteniendo las comprobaciones de seguridad y permisos.

## Verificación manual

Pruebas realizadas mediante Swagger UI (/docs):

| Endpoint | Código HTTP | Resultado |
|---|---|---|
| GET /api/incidents | 200 | Correcto: listado JSON |
| GET /api/incidents/summary | 200 | Correcto: cinco campos definidos |
| GET / | 200 | Correcto: RootResponse |

Las tres comprobaciones manuales han sido satisfactorias.

## Revisión final

Se han comprobado las 37 operaciones visibles en OpenAPI.

La unica excepcion sin esquema de exito corresponde al PATCH
de stock, que rechaza intencionadamente la edicion directa.

Las seis rutas alternativas de proveedores reutilizan los
mismos handlers y esquemas de respuesta.

Se conservan los campos con consumidores identificados en
el frontend para evitar regresiones funcionales.

La optimizacion adicional de los listados queda como mejora
posterior de la auditoria.
