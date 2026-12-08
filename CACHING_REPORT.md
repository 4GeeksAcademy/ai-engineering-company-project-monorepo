# Optimización de rendimiento y caché

## Alcance y entorno

Rama: `feature/caching-optimisation`. La medición previa y la posterior se
realizaron en el mismo contenedor, con FastAPI `TestClient`, JWT real, TinyDB
temporal y SQLite exclusivamente en memoria. No se conectó a Supabase ni a una
base de producción. Antes de modificar el código, las compilaciones existentes
del backoffice y del sitio respondieron HTTP 200; no se verificó entonces una
integración completa con el backend desde el navegador.

Se generaron 300 productos, 4.500 entradas y 1.500 salidas, con semilla 42,
dos países, seis categorías, tres unidades, siete proveedores y 14 locales.
Los datos son sintéticos. El generador del estado posterior se ejecuta desde
la raíz con:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m scripts.benchmark_inventory_cache
```

El script fuerza `DATABASE_URL` vacío, crea SQLite en memoria y almacenes
temporales de autenticación; no admite una URL de base externa. `--products`
y `--seed` permiten variar el tamaño y reproducir los datos. Los 15 ingresos
y cinco salidas por producto son un patrón de prueba, no una estimación de
tráfico real.

## Resultados de latencia

Mediciones en milisegundos, tiempos de extremo a extremo desde `TestClient`,
con una petición fría incluida en cada serie, sin concurrencia. El percentil
95 corresponde al elemento `floor(0,95 * (n - 1))` de la muestra ordenada.

| Petición                           | Muestras | Antes p50 | Después p50 | Antes p95 | Después p95 |
| ---------------------------------- | -------: | --------: | ----------: | --------: | ----------: |
| GET /inventory/products            |       30 |     8,440 |       4,695 |     9,039 |       7,053 |
| GET /inventory/products?country=CO |       30 |     6,801 |       3,570 |    10,281 |       5,070 |
| GET /inventory/products/1          |       60 |     3,360 |       2,464 |     5,637 |       3,204 |

Las medianas observadas bajaron un 44,4 %, 47,5 % y 26,7 %, respectivamente.
Después, la primera petición de cada serie tardó 48,310, 14,321 y 8,124 ms;
no se registraron individualmente los tiempos fríos anteriores. La primera
incluye inicialización de aplicación y no debe atribuirse solo a la caché.

La medición incluye autenticación, serialización, `TestClient` y, después del
cambio, middleware adicional. No incluye red real, PostgreSQL, múltiples
procesos ni cargas concurrentes. Son muestras pequeñas y no predicen la
latencia de producción. No se ha medido una mejora de JavaScript o de render:
el tamaño del resumen es limitado y `useMemo` tiene un coste propio.

El middleware añade `Server-Timing: app;dur=<ms>` para medir el tiempo hasta
obtener la respuesta. No incluye necesariamente la descarga completa del
cuerpo ni la latencia de red. La telemetría existente mide solicitudes desde
el navegador y su informe agrega medias diarias; no proporciona p95.

## Frontend

- `SupplierForm` se carga con `next/dynamic` cuando se abre el formulario;
  el listado puede utilizarse sin descargar inicialmente ese componente.
- `IncidentMetrics` se extrae y se carga cuando está disponible el resumen;
  los estados de carga y error permanecen en la página. El panel suele ser
  necesario tras llegar el resumen, por lo que su ahorro depende de la red y
  de los patrones de uso y debe medirse con un analizador de bundles.
- `useMemo` conserva las cuatro agrupaciones de métricas mientras la referencia
  de `summary` no cambie. La memoización previa del filtrado y ordenación de
  proveedores permanece intacta. No se cambia el contenido de los cálculos.

## Backend: política de caché

Los dos GET de productos se cachean en memoria durante **30 segundos** desde
la finalización de la carga. Las claves contienen la operación, el ID del
usuario autenticado y, respectivamente, `country` o el ID del producto. El
token no se guarda. FastAPI ejecuta `get_current_user` antes del handler en
cada solicitud, también en aciertos: una cuenta desactivada o un token
inválido se rechazan. Los permisos actuales no se amplían.

Se almacenan respuestas válidas, nunca excepciones o 404. La caché contiene
como máximo 256 entradas con expulsión LRU, copia los valores y usa reloj
monotónico. El límite es por número de entradas, no por bytes: un listado
grande puede ocupar bastante memoria.

Crear un producto, registrar una entrada o registrar una salida invalida toda
la caché **después de confirmar el commit**. Una escritura rechazada no la
invalida. La lectura y la operación commit/invalida comparten un bloqueo en
el mismo proceso para impedir que una lectura anterior al commit vuelva a
publicar un resultado obsoleto después de la invalidación. El bloqueo serializa
también lecturas y commits y puede generar contención; debe medirse bajo carga.

La caché y el bloqueo son **por proceso**. Otro worker, una escritura directa
en la base o un proceso externo no invalidan esta instancia: en esos casos el
stock puede quedar desactualizado hasta 30 segundos. Si se requiere frescura
inmediata entre procesos, son necesarios invalidación compartida o un diseño
con versionado transaccional; el TTL no garantiza consistencia fuerte. Las
salidas validan el stock en la base, no contra la caché. El stock local, las
órdenes y las escrituras no se cachean.

## Inventario completo de endpoints

Las columnas de coste, frecuencia y estabilidad son **estimaciones
cualitativas**, no mediciones. Frecuencia: A alta, M media, B baja; coste:
A alto, M medio, B bajo; estabilidad: A relativamente estable, M variable,
B cambia frecuentemente o contiene estado sensible. La frecuencia depende
del uso real. En todos los casos sin TTL la decisión es no introducir caché
de respuesta. Los seis alias de proveedores no aparecen en OpenAPI, pero
están registrados y tienen los mismos permisos que sus rutas principales.

| Método | Ruta                                                   | Acceso actual       | Coste | Frec. | Est. | TTL / decisión                       |
| ------ | ------------------------------------------------------ | ------------------- | ----- | ----- | ---- | ------------------------------------ |
| GET    | /                                                      | Público             | B     | B     | A    | Sin caché: respuesta mínima          |
| POST   | /auth/login                                            | Público             | M     | M     | B    | Sin caché: credenciales y token      |
| GET    | /auth/me                                               | JWT                 | B     | M     | B    | Sin caché: identidad y perfil        |
| POST   | /auth/forgot-password                                  | Público             | M     | B     | B    | Sin caché: recuperación              |
| POST   | /auth/reset-password                                   | Público             | M     | B     | B    | Sin caché: escritura de clave        |
| POST   | /auth/change-password                                  | JWT                 | M     | B     | B    | Sin caché: escritura de clave        |
| POST   | /users                                                 | Público             | M     | B     | B    | Sin caché: registro                  |
| GET    | /users                                                 | Administrador       | M     | B     | B    | Sin caché: datos personales          |
| GET    | /users/{user_id}                                       | Propietario o admin | B     | B     | B    | Sin caché: datos personales          |
| PUT    | /users/{user_id}                                       | Propietario o admin | M     | B     | B    | Sin caché: escritura                 |
| DELETE | /users/{user_id}                                       | Propietario o admin | M     | B     | B    | Sin caché: escritura                 |
| GET    | /profiles/me                                           | JWT                 | B     | M     | B    | Sin caché: perfil privado            |
| PUT    | /profiles/me                                           | JWT                 | M     | B     | B    | Sin caché: escritura                 |
| POST   | /suppliers                                             | JWT                 | M     | B     | B    | Sin caché: escritura                 |
| GET    | /suppliers                                             | JWT                 | M     | M     | M    | Sin caché: filtros y contacto        |
| GET    | /suppliers/{supplier_id}                               | JWT                 | B     | M     | M    | Sin caché: datos comerciales         |
| PATCH  | /suppliers/{supplier_id}/rate                          | JWT                 | M     | B     | B    | Sin caché: escritura                 |
| PATCH  | /suppliers/{supplier_id}/status                        | JWT                 | M     | B     | B    | Sin caché: escritura                 |
| DELETE | /suppliers/{supplier_id}                               | JWT                 | M     | B     | B    | Sin caché: escritura                 |
| POST   | /api/suppliers                                         | JWT                 | M     | B     | B    | Sin caché: alias de escritura        |
| GET    | /api/suppliers                                         | JWT                 | M     | M     | M    | Sin caché: alias de listado          |
| GET    | /api/suppliers/{supplier_id}                           | JWT                 | B     | M     | M    | Sin caché: alias de detalle          |
| PATCH  | /api/suppliers/{supplier_id}/rate                      | JWT                 | M     | B     | B    | Sin caché: alias de escritura        |
| PATCH  | /api/suppliers/{supplier_id}/status                    | JWT                 | M     | B     | B    | Sin caché: alias de escritura        |
| DELETE | /api/suppliers/{supplier_id}                           | JWT                 | M     | B     | B    | Sin caché: alias de escritura        |
| POST   | /api/incidents                                         | Público             | M     | M     | B    | Sin caché: escritura                 |
| GET    | /api/incidents                                         | Público             | M     | A     | B    | Sin caché: datos variables y filtros |
| GET    | /api/incidents/summary                                 | Público             | M     | A     | B    | Sin caché: resumen cambiante         |
| GET    | /api/incidents/{incident_id}                           | Público             | B     | M     | B    | Sin caché: incidencia cambiante      |
| PATCH  | /api/incidents/{incident_id}/status                    | Público             | M     | M     | B    | Sin caché: escritura                 |
| GET    | /inventory/products                                    | JWT                 | A     | A     | B    | 30 s; clave por usuario y país       |
| GET    | /inventory/products/{id}                               | JWT                 | M     | A     | B    | 30 s; clave por usuario e ID         |
| POST   | /inventory/products                                    | JWT                 | M     | B     | B    | Sin caché; invalida tras commit      |
| GET    | /inventory/products/{id}/locations/{location_id}/stock | JWT                 | M     | A     | B    | Sin caché: stock por local           |
| PATCH  | /inventory/products/{id}/locations/{location_id}/stock | JWT                 | B     | B     | B    | Sin caché: rechaza edición directa   |
| POST   | /inventory/orders/inbound                              | JWT                 | M     | M     | B    | Sin caché; invalida tras commit      |
| POST   | /inventory/orders/outbound                             | JWT                 | M     | M     | B    | Sin caché; invalida tras commit      |
| GET    | /inventory/orders                                      | JWT                 | A     | M     | B    | Sin caché: movimientos y UUID        |
| POST   | /telemetry/events                                      | Público             | M     | A     | B    | Sin caché: ingestión                 |
| GET    | /telemetry/report                                      | Público             | A     | B     | M    | Caché previa de 60 s; no modificada  |
| GET    | /reporting/weekly-location-performance                 | JWT                 | A     | M     | M    | Sin caché: métricas comerciales      |
| GET    | /reporting/pipeline-runs/latest                        | JWT                 | M     | B     | B    | Sin caché: ejecución reciente        |
| POST   | /reporting/pipeline-runs                               | JWT                 | A     | B     | B    | Sin caché: inicia pipeline           |

## Privacidad y permisos existentes

Los endpoints de incidencias y telemetría son públicos actualmente. Inventario,
proveedores y reporting exigen JWT, pero no distinguen roles; las órdenes
incluyen `user_uuid`, y el informe de telemetría es público. Esta optimización
no modifica esas políticas: deben revisarse separadamente antes de despliegue.
No se cachean credenciales, perfiles, tokens, órdenes ni respuestas de error.
La caché de productos contiene datos comerciales y stock; no es una frontera de
seguridad ni debe compartirse con clientes o almacenarse en registros.

## Verificación

- 212 pruebas Python aprobadas, incluidas las suites de API y pipeline y seis
  pruebas nuevas de caché; una advertencia de deprecación de Starlette.
- 75 pruebas Jest aprobadas; comprobaciones TypeScript y ESLint correctas.
- Compilación de producción Next correcta. Dos pruebas Playwright aprobadas
  con API simulada en un contenedor sin red externa.
- Las pruebas de caché cubren TTL, capacidad, filtros, separación por usuario,
  rechazo de autenticación en aciertos, 404, invalidación tras escrituras,
  errores de escritura y una carrera de lectura e invalidación en proceso.
- No se ha validado la consistencia entre workers ni una integración completa
  con PostgreSQL. La cobertura global no se midió en esta ejecución.
