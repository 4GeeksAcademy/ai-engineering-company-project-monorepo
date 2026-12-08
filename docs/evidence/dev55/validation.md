# DEV-55: validacion aislada

## Correcciones posteriores

La medicion aislada en un proceso frio separo la primera insercion en PostgreSQL (138,38 ms) y la primera publicacion en Redis (781,33 ms); la siguiente insercion y publicacion tardaron 23,39 y 3,52 ms. El perfil de la publicacion atribuyo 336 ms acumulados a importaciones y 298 ms a la primera adquisicion del productor de Celery. Se precargan el pool de productores y el backend al arrancar la API, sin conectar obligatoriamente a Redis.

Tres primeras peticiones autenticadas despues de reinicios independientes de la API devolvieron 202 en **132,87; 161,17; 117,48 ms**. Cinco peticiones posteriores, con el worker activo, devolvieron 202 en **41,30; 23,94; 36,00; 38,55; 25,45 ms**. Son mediciones locales puntuales, no una garantia de latencia bajo carga o fallos de red. Las mediciones anteriores que superaron 200 ms se conservan mas abajo.

La tarea `6d951c54-8507-4e1a-9e9c-193856020a06` termino en `success` con 14 filas. El fallo controlado `eb3c3575-bc2e-4b88-b4ca-a1484576eb27` devolvio 202 en 32,92 ms y despues HTTP 200 con estado `failure`. Logs reales filtrados:

```text
[2026-12-05 14:51:11,012] task_id=eb3c3575-bc2e-4b88-b4ca-a1484576eb27 attempt=1 status=started duration=0 error=
[2026-12-05 14:51:11,574] task_id=eb3c3575-bc2e-4b88-b4ca-a1484576eb27 attempt=1 status=retry duration=0.562 error=Datos incompletos: publicacion cancelada
[2026-12-05 14:51:11,602] retry: Retry in 1s: ValueError('Datos incompletos: publicacion cancelada')
[2026-12-05 14:51:12,583] task_id=eb3c3575-bc2e-4b88-b4ca-a1484576eb27 attempt=2 status=started duration=0 error=
[2026-12-05 14:51:13,142] task_id=eb3c3575-bc2e-4b88-b4ca-a1484576eb27 attempt=2 status=retry duration=0.558 error=Datos incompletos: publicacion cancelada
[2026-12-05 14:51:13,151] retry: Retry in 2s: ValueError('Datos incompletos: publicacion cancelada')
[2026-12-05 14:51:15,146] task_id=eb3c3575-bc2e-4b88-b4ca-a1484576eb27 attempt=3 status=started duration=0 error=
[2026-12-05 14:51:17,706] task_id=eb3c3575-bc2e-4b88-b4ca-a1484576eb27 attempt=3 status=failure duration=2.561 error=Datos incompletos: publicacion cancelada
```

Registro DLQ real en PostgreSQL:

```text
task_id                              | attempt | error_message                           | failed_at
eb3c3575-bc2e-4b88-b4ca-a1484576eb27 | 3       | Datos incompletos: publicacion cancelada | 2026-12-05 14:51:17.720603+00
```

La politica conserva `max_retries=3` como techo de Celery, pero limita la aplicacion a un intento inicial y dos reintentos, para entrar en DLQ tras tres fallos consecutivos. La prueba automatizada comprueba el limite y los retrasos de 1 y 2 segundos.

### Decision sobre el enunciado

El [enunciado de 4Geeks](https://github.com/4GeeksAcademy/ai-engineering-syllabus/blob/main/content/projects/ai-eng-message-queue/README.es.md) exige configurar `max_retries=3`, menciona enviar a la DLQ al superar ese maximo y tambien evalua que se haga tras tres fallos consecutivos. En Celery, tres reintentos efectivos implicarian hasta cuatro intentos en total: uno inicial y tres reintentos.

La decision adoptada prioriza la DLQ tras el tercer fallo: `max_retries=3` permanece configurado, pero un limite adicional detiene la tarea antes del tercer reintento. Por tanto, se cumple el valor configurado y el umbral de tres fallos, pero **no** una interpretacion que exija ejecutar los tres reintentos o esperar a superar ese maximo. El fallo 3 se registra en la DLQ; la perdida del worker se trata por separado y no incrementa necesariamente el contador de reintentos.

### Alcance observable de la exclusion

La herramienta de lectura informa que `data/pipelines/pipeline.py` esta configurado como ignorado por Copilot. El archivo esta versionado por Git y `git check-ignore` no identifica una regla de Git que lo excluya. No hay directorios `.github` ni `.vscode` en la raiz del workspace. Esta informacion no identifica la regla exacta ni permite determinar si procede de la organizacion, el repositorio o el cliente; debe comprobarla un administrador autorizado. No se han modificado politicas de acceso.

Segun la [documentacion de GitHub sobre exclusiones](https://docs.github.com/en/copilot/how-tos/configure-content-exclusion/exclude-content-from-copilot), las reglas pueden administrarse a nivel de repositorio, organizacion o empresa. Un administrador autorizado puede revisar **Settings > Copilot > Content exclusion** y las reglas heredadas; esa revision no requiere modificar la politica. Solo si la organizacion autoriza expresamente compartir el contenido con Copilot, puede facilitarse el fragmento minimo necesario, sin credenciales ni datos sensibles. Mientras el archivo siga excluido, cualquier cambio directo seguira bloqueado; otra opcion es que una persona autorizada aplique el parche y ejecute las pruebas.

Regresion final: `121 passed, 1 warning in 36.29s` para tareas, pipeline, cron, autenticacion, cache y telemetria. La advertencia de Starlette sobre `TestClient` permanece. Flower `/tasks` respondio HTTP 200 despues de las pruebas.

**Pendiente:** los snapshots siguen duplicandose en reejecuciones de una semana. El archivo propietario `data/pipelines/pipeline.py` esta excluido por la configuracion de Copilot y no pudo inspeccionarse ni modificarse en esta validacion. Se necesita acceso a ese archivo para corregir y verificar la idempotencia sin impedir actualizaciones legitimas.

La tarea Celery recibe el resultado solo despues de ejecutar el flujo, que ya ha podido escribir el snapshot. Un marcador persistente por `task_id` no evita duplicados si el worker cae despues de escribir y antes de registrar el resultado, ni cubre una solicitud nueva con otro ID. Un marcador solo por semana impediria procesar cambios legitimos. La consulta de auditoria de `2026-12-07` mostro dos ejecuciones completadas y una unica huella de origen distinta, pero el contrato visible no permite confirmar de forma atomica que esa huella siga representando los datos que el flujo procesara. Por tanto, no se ha implementado una deduplicacion desde Celery: garantizarla requiere un contrato de publicacion idempotente coordinado con el flujo y pruebas de cambios de origen y caidas intermedias.

Las secciones siguientes documentan la validacion anterior a estas correcciones; sus resultados historicos no se han modificado.

## Entorno

Validacion del 5 de diciembre de 2026 con `docker compose -p dev55-proof -f docker-compose.yml -f docs/evidence/dev55/compose.test.yml`. PostgreSQL `dev55_test`, Redis, API, worker y Flower son del proyecto aislado. Se aplicaron `schema.test.sql` y `infra/migrations/20261205_async_tasks.sql`; los datos y usuarios empleados son sinteticos. PostgreSQL no publica puertos. Durante la validacion se utilizo un archivo vacio para impedir que API y worker cargaran el `.env` del repositorio. La configuracion actual usa `isolation.conf` para ese fin y recibe las claves de prueba por variables externas, en lugar de guardarlas en el repositorio.

API `/` y Flower `/` respondieron HTTP 200. El worker respondio `pong`. La migracion creo las dos tablas. Las imagenes de API, worker y Flower se construyeron correctamente.

## POST y latencia

Mediciones reales de peticiones autenticadas `POST /reporting/pipeline-runs`:

| Situacion                                                  | HTTP |                               Tiempo |
| ---------------------------------------------------------- | ---- | -----------------------------------: |
| Primera peticion, antes de corregir importacion del worker | 202  |                            730,10 ms |
| Siguiente peticion                                         | 202  |                            111,16 ms |
| Worker recien recreado                                     | 202  |                            440,96 ms |
| Worker detenido, cinco peticiones                          | 202  | 40,05; 19,98; 21,89; 19,83; 13,54 ms |
| Primera peticion tras reiniciar API                        | 202  |                            225,92 ms |

El requisito de menos de 200 ms **no queda satisfecho de forma consistente**. Las cinco mediciones con el worker detenido no son una prueba de carga ni justifican un percentil.

## Estados HTTP reales

La tarea `bfd5bc7b-08af-4d26-99ad-d91daf5db8e8`, enviada para una semana con un evento sintetico invalido, fue observada pendiente y finalmente fallida:

```json
{"task_id":"bfd5bc7b-08af-4d26-99ad-d91daf5db8e8","status":"pending","result":null}
{"http_status":200,"task_id":"bfd5bc7b-08af-4d26-99ad-d91daf5db8e8","status":"failure","result":"Datos incompletos: publicacion cancelada"}
```

Una segunda tarea con el mismo fallo fue observada durante un reintento:

```json
{
  "http_status": 200,
  "body": {
    "task_id": "19010516-00d2-4f4a-941d-1cfb3344dcf9",
    "status": "retry",
    "result": null
  }
}
```

La tarea real exitosa se observo primero en `started` y luego en `success`:

```json
{"http_status":200,"body":{"task_id":"1b499cb0-922d-4398-9166-ea966cd607c7","status":"started","result":null}}
{"http_status":200,"task_id":"1b499cb0-922d-4398-9166-ea966cd607c7","status":"success","result":{"rows_loaded":14}}
```

La respuesta completa de exito incluyo `run_id=c84fc719-b4ea-4c31-b850-f5d5fab3dd10`, `week_start=2026-12-07` y `status=Completed`.

## Logs del worker

Extractos reales filtrados por ID; la duracion esta en segundos:

```text
[2026-12-05 13:49:36,013] task_id=1b499cb0-922d-4398-9166-ea966cd607c7 attempt=1 status=started duration=0 error=
[2026-12-05 13:50:00,647] task_id=1b499cb0-922d-4398-9166-ea966cd607c7 attempt=1 status=success duration=24.635 error=
[2026-12-05 13:53:52,283] task_id=bfd5bc7b-08af-4d26-99ad-d91daf5db8e8 attempt=1 status=started duration=0 error=
[2026-12-05 13:54:09,393] task_id=bfd5bc7b-08af-4d26-99ad-d91daf5db8e8 attempt=1 status=retry duration=17.110 error=Datos incompletos: publicacion cancelada
[2026-12-05 13:54:09,491] retry: Retry in 1s: ValueError('Datos incompletos: publicacion cancelada')
[2026-12-05 13:54:20,063] task_id=bfd5bc7b-08af-4d26-99ad-d91daf5db8e8 attempt=2 status=started duration=0 error=
[2026-12-05 13:54:22,574] task_id=bfd5bc7b-08af-4d26-99ad-d91daf5db8e8 attempt=2 status=retry duration=2.512 error=Datos incompletos: publicacion cancelada
[2026-12-05 13:54:22,587] retry: Retry in 2s: ValueError('Datos incompletos: publicacion cancelada')
[2026-12-05 13:54:24,579] task_id=bfd5bc7b-08af-4d26-99ad-d91daf5db8e8 attempt=3 status=started duration=0 error=
[2026-12-05 13:54:26,859] task_id=bfd5bc7b-08af-4d26-99ad-d91daf5db8e8 attempt=3 status=retry duration=2.280 error=Datos incompletos: publicacion cancelada
[2026-12-05 13:54:26,870] retry: Retry in 4s: ValueError('Datos incompletos: publicacion cancelada')
[2026-12-05 13:54:30,866] task_id=bfd5bc7b-08af-4d26-99ad-d91daf5db8e8 attempt=4 status=started duration=0 error=
[2026-12-05 13:54:31,416] task_id=bfd5bc7b-08af-4d26-99ad-d91daf5db8e8 attempt=4 status=failure duration=0.550 error=Datos incompletos: publicacion cancelada
```

El tiempo real entre ejecuciones puede superar el countdown por concurrencia o carga. El worker tambien registro las trazas completas. Antes de anadir `PYTHONPATH=/app`, dos tareas fallaron con `No module named 'data'`; se corrigio la configuracion y se comprobo el exito anterior.

## DLQ y mensajes

Consulta PostgreSQL real tras el fallo controlado:

```text
task_id                              | attempt | error_message                         | failed_at
bfd5bc7b-08af-4d26-99ad-d91daf5db8e8 | 4       | Datos incompletos: publicacion cancelada | 2026-12-05 13:54:31.442229+00
```

Con el worker detenido, Redis contenia cinco mensajes de 999 bytes cada uno; cada cuerpo contenia solo `["YYYY-MM-DD", "api"]` como argumentos. Al detener la API la cola seguia teniendo cinco mensajes. Posteriormente, al detener la API con el worker activo, este respondio `pong` y Redis todavia tenia un mensaje pendiente; las tareas continuaron y se observaron estados `success` y `failure` sin la API.

## Frontend e idempotencia

El backoffice consulta `/api/reporting/weekly-location-performance`, no el POST modificado. Una consulta directa al backend de la semana `2026-12-07` devolvio HTTP 200 y 14 locales con los campos existentes. Los consumidores externos del POST anterior deben adaptarse al nuevo contrato 202 y polling; no se ha probado un navegador del backoffice.

Dos ejecuciones exitosas para `2026-12-07` (`c84fc719-b4ea-4c31-b850-f5d5fab3dd10` y `663c2c3e-8170-4cf8-afd9-8400ea84d5a1`) dejaron 14 filas en reporting, pero generaron dos snapshots `weekly-<run_id>.json`. Se confirma el riesgo de snapshots duplicados en reejecuciones; no se ha demostrado una caida tras escribir un snapshot y antes de completar una tarea.

## Pruebas y limites

```text
41 passed, 1 warning in 5.31s
```

La advertencia es `StarletteDeprecationWarning` sobre `httpx` en `TestClient`. Incluye pruebas de DEV-55, pipeline, cron nocturno y reporte de telemetria. `docker compose config --quiet` y `git diff --check` pasaron. El worker informo que se ejecuta como root; es un riesgo operativo pendiente.

## Contraste con 4Geeks

Se consulto el [enunciado oficial de Colas de Mensajes y Tareas Asincronas](https://github.com/4GeeksAcademy/ai-engineering-syllabus/blob/main/content/projects/ai-eng-message-queue/README.es.md). Redis, broker y backend, worker independiente, estado HTTP, mensajes ligeros, backoff, DLQ persistente, logs, limite de tiempo y disponibilidad HTTP de Flower se comprobaron en esta validacion o en las pruebas automatizadas. La eleccion del pipeline como operacion mas lenta no se ha respaldado con una comparativa de tiempos frente a todas las demas operaciones.

Quedan sin aprobar o sin verificar:

- Latencia inferior a 200 ms en todos los casos: tres mediciones superaron el umbral.
- DLQ tras tres fallos consecutivos: la configuracion solicitada de `max_retries=3` ejecuta un intento inicial y tres reintentos, por lo que entra en DLQ tras el cuarto fallo.
- Flower mostrando visualmente tareas completadas y fallidas: no se ha verificado en navegador ni obtenido captura. Playwright no pudo arrancar porque falta `libglib-2.0.so.0` en el entorno.
- PR, push, etiqueta y merge: no realizados; la solicitud vigente prohibe commit y push.

## Flower en Codespaces

En la pestana **Ports** de VS Code, reenvia el puerto `5555` y abre su enlace en el navegador. En Flower, abre **Tasks** (`/tasks`) y filtra por `SUCCESS` o `FAILURE`; busca los IDs anteriores para la captura. El laboratorio debe seguir en ejecucion. La pagina `/tasks` devolvio HTTP 200; no se ha tomado ni verificado una captura visual. La API REST `/api/tasks` devolvio HTTP 401 sin autenticacion; no se habilito acceso anonimo a esa API. Mantener el puerto privado: Flower puede mostrar argumentos y resultados.

El usuario confirmo posteriormente que obtuvo una captura de Flower con tareas `SUCCESS` y `FAILURE`; la imagen no se ha incorporado ni inspeccionado en el repositorio.

Para utilizar el Compose de pruebas actualizado, define `DEV55_TEST_DB_PASSWORD` y `DEV55_TEST_JWT_SECRET` en el entorno local. La contrasena de PostgreSQL debe ser segura para una URL, por ejemplo hexadecimal. Para comprobar el servicio actual y abrir Flower desde el terminal del Codespace:

```sh
docker compose -p dev55-proof -f docker-compose.yml -f docs/evidence/dev55/compose.test.yml ps flower
curl -fsS -o /dev/null -w 'Flower HTTP %{http_code}\n' http://127.0.0.1:5555/tasks
"$BROWSER" http://127.0.0.1:5555/tasks
```

Si el navegador no puede abrir `localhost`, usar la direccion reenviada de la pestana **Ports**. En **Tasks**, buscar `6d951c54-8507-4e1a-9e9c-193856020a06` para la tarea exitosa y `eb3c3575-bc2e-4b88-b4ca-a1484576eb27` para la fallida. No se ha comprobado visualmente que Flower conserve esas filas; reiniciarlo puede perder su historial en memoria.

Cuando termine la captura, detener solo el laboratorio con:

```sh
docker compose -p dev55-proof -f docker-compose.yml -f docs/evidence/dev55/compose.test.yml down --volumes
```
