# Brasaland — Business Performance Pipeline Design

## 1. Current State — Estado actual

Brasaland dispone de un sistema de telemetría que recibe eventos
mediante POST /telemetry/events y los almacena en la tabla
telemetry_events de PostgreSQL/Supabase.

Los eventos se validan mediante el contrato definido en
docs/telemetry/event-schemas.json.

La tabla almacena los siguientes campos utilizados por el receptor:

- timestamp
- service
- event_type
- level
- value
- message
- tags

Las propiedades originales del evento se almacenan en tags
como JSON.

El reporte técnico existente, GET /telemetry/report, proporciona:

- Volumen de eventos por día.
- Tasa de errores por servicio.
- Latencia por ruta.

El reporte utiliza por defecto un intervalo de siete días
y una caché de 60 segundos.

El catálogo de telemetría contempla los siguientes eventos
relevantes para el pipeline de negocio:

- inbound_order_created
- outbound_order_created
- stock_waste_registered
- stock_threshold_triggered
- ingredient_price_variance_detected

La presencia de estos eventos en el contrato no garantiza
que todos estén instrumentados o almacenados en producción.
Su disponibilidad deberá verificarse antes de implementar
el pipeline.

### Brecha de negocio

El reporte técnico permite evaluar el funcionamiento de la
aplicación, pero no permite comparar el costo de compra,
el costo de merma y la eficiencia operativa de los 14 locales.

Mariana (CEO) y Felipe (Director de Operaciones) necesitan
un reporte semanal que centralice esta información y permita
identificar locales que requieren acciones correctivas.

## 2. Propósito del pipeline

Generar cada lunes el Reporte Semanal de Costo y Merma por
Local para Mariana y Felipe, calculando el costo de compra,
costo de merma, ratio de merma, frecuencia de quiebre de
stock y frecuencia de alertas de precio a partir de los
eventos obligatorios de telemetría de Brasaland.

### Audiencia y frecuencia

- Audiencia: Mariana, CEO, y Felipe, Director de Operaciones.
- Frecuencia: semanal.
- Ejecución prevista: lunes a las 06:00 UTC.
- Periodo: semana ISO anterior completa.
- Granularidad: una fila por local y semana.
- Dimensiones: location_id, country y week_start.

El reporte permitirá comparar los 14 locales de Colombia
y Estados Unidos.

## 3. Formato de extracción

La fuente principal es telemetry_events, en modo solo lectura.

La extracción se realizará mediante SQL utilizando la conexión
existente a PostgreSQL/Supabase.

Los datos se reciben continuamente mediante lotes JSON enviados
a POST /telemetry/events, con un máximo de 20 eventos por lote.

El pipeline leerá timestamp, event_type y tags, filtrando por
el intervalo semanal UTC y los eventos definidos en el BRIEFING.

El intervalo será cerrado al inicio y abierto al final:
desde el lunes a las 00:00 UTC hasta el lunes siguiente
a las 00:00 UTC, excluido.

### Campos de dominio

| Campo              | Descripción                                 |
| ------------------ | ------------------------------------------- |
| location_id        | Identificador entero del local, del 1 al 14 |
| country            | CO o US                                     |
| product_id         | Identificador SQL del ingrediente           |
| product_category   | Categoría del ingrediente                   |
| quantity           | Cantidad asociada al evento                 |
| unit               | kg, litro o unidad                          |
| currency           | COP o USD                                   |
| inbound_order_id   | Identificador de IngredientEntry            |
| outbound_order_id  | Identificador de IngredientExit             |
| unit_cost          | Costo unitario en moneda local              |
| reason             | Motivo de merma                             |
| threshold_quantity | Stock mínimo configurado                    |
| previous_stock     | Stock anterior al movimiento                |
| variance_pct       | Variación porcentual del precio             |

Los motivos de merma admitidos son expired, kitchen_error
y theft_suspected.

### Adecuaciones necesarias del contrato

El evento inbound_order_created ya permite unit_cost,
pero actualmente no es obligatorio.

El evento stock_waste_registered no dispone de unit_cost
en su esquema actual.

Antes de implementar el cálculo monetario se deberá garantizar
que ambos eventos incluyan el costo unitario real mediante
una extensión aditiva del contrato y de la captura.

No se crearán nuevos tipos de eventos.

Los eventos históricos sin costo deberán recuperarlo de una
fuente de dominio verificable, si existe. En caso contrario,
se registrará una incidencia de calidad y no se publicarán
costos incompletos como si fueran cero.

El campo eventId existe en el envelope original, pero el
receptor actual no lo conserva al construir la fila almacenada.
Esta limitación afecta a la deduplicación del origen.

El pipeline no modificará telemetry_events. Cualquier mejora
de persistencia del envelope deberá tratarse por separado
como una mejora del sistema de captura.

## 4. Flujo de datos

```mermaid
flowchart TD
    A["Supabase: telemetry_events"] --> B["Extract: extract_telemetry_events"]
    B --> C["Transform: transform_weekly_location_performance"]
    C --> D["Load: load_weekly_location_performance"]
    D --> E["reporting.weekly_location_performance"]
    E --> F["services/reporting"]
    F --> G["Reporte Semanal de Costo y Merma por Local"]
    C --> H["Snapshot opcional: data/eval"]
    B -.-> I["Registro de ejecución"]
    C -.-> I
    D -.-> I
```

### Extract — Extracción

Leer los eventos de la semana seleccionada desde
telemetry_events y recuperar el catálogo de locales
del dominio de inventario para identificar los 14 locales
y sus países.

Los eventos se representarán como una colección de registros
con timestamp, event_type y propiedades normalizadas.

La consulta será exclusivamente de lectura.

### Transform — Transformación

Validar los identificadores, cantidades, costos, monedas
y campos requeridos de cada evento.

Normalizar location_id como texto para cumplir el esquema
de destino, conservando el identificador real del dominio.

Agrupar por location_id, country y week_start.

Calcular los cinco KPIs definidos en el BRIEFING:

| KPI                             | Campo de destino         | Cálculo                                                 |
| ------------------------------- | ------------------------ | ------------------------------------------------------- |
| Costo de compra por local       | total_purchase_cost      | Suma de quantity \* unit_cost de inbound_order_created  |
| Costo de merma por local        | total_waste_cost         | Suma de quantity \* unit_cost de stock_waste_registered |
| Ratio de merma                  | waste_ratio              | total_waste_cost / total_purchase_cost                  |
| Frecuencia de quiebre de stock  | stockout_events_count    | Conteo de stock_threshold_triggered                     |
| Frecuencia de alertas de precio | price_alert_events_count | Conteo de ingredient_price_variance_detected            |

Si total_purchase_cost es cero y los datos están completos,
waste_ratio será cero, según el BRIEFING.

Los importes se calcularán con precisión decimal.

outbound_order_created se utilizará como contexto operativo
para detectar anomalías, sin añadir un sexto KPI.

Se incluirán los 14 locales mediante el catálogo de dominio,
incluso aquellos sin actividad, siempre que se haya validado
la integridad de la captura.

### Restricciones monetarias

- CO utiliza COP.
- US utiliza USD.
- No se realizará conversión de monedas.
- No se sumarán valores monetarios de distintas monedas.
- El reporte permitirá agrupar los locales por país.

### Load — Carga

Guardar los resultados en la tabla
reporting.weekly_location_performance.

La carga utilizará una transacción PostgreSQL y un upsert
basado en location_id y week_start.

No se añadirán resultados del pipeline a telemetry_events.

## 5. Destination table — Tabla de destino

La tabla será creada durante la fase de implementación
con el esquema exacto del BRIEFING.

```sql
CREATE SCHEMA IF NOT EXISTS reporting;

CREATE TABLE reporting.weekly_location_performance (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    location_id text NOT NULL,
    country text NOT NULL,
    week_start date NOT NULL,
    total_purchase_cost numeric NOT NULL DEFAULT 0,
    total_waste_cost numeric NOT NULL DEFAULT 0,
    waste_ratio numeric NOT NULL DEFAULT 0,
    stockout_events_count integer NOT NULL DEFAULT 0,
    price_alert_events_count integer NOT NULL DEFAULT 0,
    currency text NOT NULL,
    computed_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (location_id, week_start)
);
```

El constraint UNIQUE (location_id, week_start) garantiza
que exista una única fila por local y semana.

## 6. Resiliencia e idempotencia

### Duplicados en el origen

La clave prevista para deduplicar eventos en el envelope
es eventId, un UUID único por evento.

El receptor actual no conserva este identificador en la fila
de telemetry_events. Por tanto, no es posible garantizar
una deduplicación histórica completa mediante eventId.

Para los datos actuales se utilizarán claves de negocio
verificables:

- Compras: event_type, location_id, product_id e inbound_order_id.
- Consumos y mermas: event_type, location_id, product_id
  y outbound_order_id.
- Quiebres de stock: location_id, product_id y outbound_order_id.
- Alertas de precio: location_id, product_id, inbound_order_id
  y supplier_key.

Estas claves se validarán contra la granularidad real
de las órdenes antes de utilizarlas.

Cuando exista ambigüedad entre dos eventos legítimos y un
duplicado, se registrará una incidencia de calidad en lugar
de eliminar registros arbitrariamente.

### Actualizaciones de registros existentes

La estrategia será recalcular completamente la semana afectada
en lugar de incrementar los agregados existentes.

Para movimientos corregidos se utilizarán los identificadores
persistidos de las órdenes y su estado vigente verificable.

Si no se dispone de una versión o referencia que permita
identificar la corrección, la corrida deberá registrar el
conflicto y evitar publicar resultados incorrectos.

### Estrategia de carga

El upsert se apoyará en la clave única:

(location_id, week_start)

Si una fila no existe, se insertará.

Si ya existe, se sustituirán los KPIs por los nuevos valores
calculados, sin sumar los importes anteriores.

El identificador id se conservará en las actualizaciones.

computed_at se actualizará cuando cambien los datos calculados,
evitando modificaciones innecesarias al repetir una corrida
con resultados idénticos.

### Recuperación después de un fallo

La carga completa de una semana se realizará dentro de una
transacción.

Si falla antes del commit, se realizará rollback.

Si el commit se completó antes de una interrupción, la
siguiente ejecución volverá a calcular los resultados y
aplicará el mismo upsert sin producir duplicados.

El checkpoint será la última semana publicada correctamente,
registrada junto al estado de ejecución.

### Eventos tardíos

Cada lunes se procesará la semana anterior y se revisarán
las dos semanas completas anteriores como ventana de
reconciliación.

Si llega un evento retrasado, se recalculará su semana ISO
completa y se actualizará la fila correspondiente mediante
upsert.

Los eventos más antiguos podrán procesarse mediante una
ejecución manual indicando week_start.

Cada recalculo conservará su registro de auditoría.

## 7. Observabilidad y registro de ejecución

Se propone una tabla de control independiente:
reporting.pipeline_runs.

| Campo             | Tipo        | Justificación                              |
| ----------------- | ----------- | ------------------------------------------ |
| run_id            | uuid        | Identificar cada ejecución                 |
| started_at        | timestamptz | Registrar el inicio                        |
| finished_at       | timestamptz | Registrar el final y calcular duración     |
| records_processed | integer     | Medir los eventos procesados               |
| status            | text        | Identificar éxito, ejecución o fallo       |
| errors            | jsonb       | Registrar errores de forma estructurada    |
| week_start        | date        | Identificar la semana procesada            |
| records_extracted | integer     | Comprobar el volumen de entrada            |
| duplicate_count   | integer     | Detectar duplicados                        |
| rejected_count    | integer     | Registrar problemas de calidad             |
| rows_loaded       | integer     | Verificar los resultados publicados        |
| trigger           | text        | Diferenciar ejecución manual y programada  |
| source_hash       | text        | Identificar el conjunto de datos procesado |

Los estados principales serán Running, Completed y Failed.

La metadata deberá persistirse incluso cuando falle una tarea
crítica. Si la base de datos no está disponible, se utilizará
un log estructurado de respaldo.

Los errores no deberán contener credenciales ni datos personales.

## 8. Mapeo a Prefect 3

### Flow principal

weekly_location_performance_flow

Entrada: week_start opcional.

Salida: metadata de ejecución y número de filas publicadas.

El flow coordinará la extracción, transformación y carga
de cada semana seleccionada.

### Tasks

| Task                                  | Entrada                       | Salida                        |
| ------------------------------------- | ----------------------------- | ----------------------------- |
| extract_telemetry_events              | week_start                    | Eventos y catálogo de locales |
| transform_weekly_location_performance | Eventos, locales y week_start | KPIs por local                |
| load_weekly_location_performance      | Filas agregadas               | Número de filas publicadas    |
| export_validation_snapshot            | Filas agregadas               | Archivo de validación         |
| record_pipeline_run                   | Metadata                      | Registro de auditoría         |

### Reintentos

Las tareas que consulten o escriban en PostgreSQL/Supabase
tendrán tres reintentos, con esperas de 10, 30 y 60 segundos.

Esta estrategia permite superar interrupciones temporales
de conectividad sin realizar reintentos indefinidos.

Los errores de validación permanentes no se resolverán
mediante reintentos.

### Caché

La transformación utilizará cache_key_fn y cache_expiration
con una duración de una hora.

La clave incluirá:

- Semana procesada.
- Hash determinista de los eventos extraídos.
- Hash del catálogo de locales.
- Versión de la lógica de transformación.

Si aparecen nuevos eventos o correcciones, cambiará la clave
y se recalcularán los KPIs.

### Tarea opcional

export_validation_snapshot guardará un resumen de validación
en data/eval/.

Se invocará con return_state=True.

Si falla, se registrará una advertencia y el pipeline podrá
continuar con la carga principal.

Los fallos de extracción, transformación o carga son críticos
y no deberán ocultarse.

### Estados de Prefect

- Running: el flow o la task está ejecutándose.
- Completed: la ejecución terminó correctamente.
- Failed: una tarea crítica no pudo completarse.

Un fallo opcional podrá quedar registrado sin impedir que
el flow termine en Completed.

### Prefect Blocks

Se propone utilizar bloques de configuración para:

- Credenciales de PostgreSQL/Supabase.
- Configuración de conexión.
- Parámetros operativos del pipeline.

Las credenciales se obtendrán de bloques secretos o variables
de entorno protegidas.

No se almacenarán contraseñas ni claves en el repositorio.

## 9. Integración con la aplicación

Los nuevos endpoints se implementarán en services/reporting/,
separados del módulo services/telemetry/.

El módulo HTTP importará las funciones desde data/pipelines/.
La lógica ETL permanecerá en data/pipelines/ y data/process/.

### GET /reporting/weekly-location-performance

Función: get_weekly_location_performance(week_start).

Aceptará week_start como parámetro opcional.

Si no se indica, devolverá la semana publicada más reciente.

La respuesta incluirá todos los locales correspondientes
a la semana seleccionada, con el contrato del BRIEFING.

Ejemplo ilustrativo:

```json
{
  "week_start": "2026-07-13",
  "locations": [
    {
      "location_id": "1",
      "country": "CO",
      "total_purchase_cost": 8420000,
      "total_waste_cost": 610000,
      "waste_ratio": 0.0724466825,
      "stockout_events_count": 2,
      "price_alert_events_count": 1,
      "currency": "COP"
    }
  ]
}
```

Los valores del ejemplo no corresponden a una ejecución real.
El identificador numérico se serializa como texto para
respetar el tipo de la columna de destino.

### GET /reporting/pipeline-runs/latest

Función: get_latest_pipeline_run().

Devolverá el estado, la hora de inicio, la hora de fin,
los registros procesados y los errores de la última corrida.

### POST /reporting/pipeline-runs

Flow: weekly_location_performance_flow.

Permitirá solicitar una ejecución manual indicando
opcionalmente week_start.

Devolverá el identificador y estado de la ejecución.

Los endpoints seguirán las convenciones de autenticación
y respuesta del backend existente.

El disparo manual estará restringido a usuarios autorizados.

## 10. Organización de archivos

```text
data/
    raw/
    process/
        weekly_location_performance.py
    pipelines/
        PIPELINE_DESIGN.md
        pipeline.py
    eval/
services/
    reporting/
        __init__.py
        routes.py
    telemetry/
        analysis.py
```

pipeline.py contendrá el flow principal y el punto de entrada.

data/process/ contendrá transformaciones reutilizables.

data/eval/ contendrá snapshots de validación.

services/reporting/ contendrá los endpoints de negocio.

Los archivos de implementación se crearán en la Parte 2.

## 11. Ejecución prevista

El pipeline tendrá una frecuencia semanal cada lunes
a las 06:00 UTC.

El comando previsto para la Parte 2 será:

```bash
python data/pipelines/pipeline.py
```

También se permitirá seleccionar manualmente una semana:

```bash
python data/pipelines/pipeline.py --week-start 2026-07-13
```

En esta primera fase solo se documenta el diseño.
La ejecución y las pruebas se realizarán durante
las siguientes fases del proyecto.

## 12. Preguntas de diseño

### 12.1 Duplicados en el origen

eventId será la clave de deduplicación del envelope.
Mientras no esté persistida, se utilizarán las claves de
negocio verificadas descritas en la sección 6.

La deduplicación se realizará antes de calcular los KPIs.

### 12.2 Reintento después de un fallo

La carga será transaccional y utilizará upsert sobre
location_id y week_start.

Repetir una semana sustituirá sus resultados por los valores
recalculados sin incrementar los valores anteriores.

### 12.3 Eventos tardíos

Se recalculará la semana ISO a la que pertenece el evento.

Se utilizará una ventana de reconciliación de tres semanas
completas y ejecuciones manuales para periodos anteriores.

### 12.4 Silencio frente a ausencia real

Se distinguirá entre una ejecución correcta con actividad cero
y una ejecución fallida o no realizada.

Se comprobarán los registros de ejecución, la disponibilidad
de la fuente, el volumen de eventos y las órdenes del dominio.

Si no puede confirmarse la integridad de la captura, no se
interpretará automáticamente la ausencia de eventos como
actividad cero.

### 12.5 Trazabilidad de la recolección

Se utilizarán timestamp, event_type, location_id, product_id,
identificadores de órdenes y run_id para reconstruir el
origen de los agregados.

Se registrarán los intervalos procesados, el hash de entrada
y los conteos de extracción, validación y carga.

eventId y requestId permitirán una trazabilidad más completa
cuando estén disponibles en la persistencia.

### 12.6 Crecimiento frente a pérdida de datos

Se comparará el volumen de eventos por local, tipo y semana.

También se comprobarán los registros de recepción, rechazo,
duplicados y las órdenes reales del inventario.

Un aumento del volumen no se interpretará automáticamente
como crecimiento del negocio.

### 12.7 Caída de base de datos

Las tareas externas tendrán reintentos configurados.

Si la carga falla, se realizará rollback y se retomará la
semana desde el último checkpoint confirmado.

El upsert permitirá repetir la operación sin duplicados.

### 12.8 Buffer en el frontend

Se propone un buffer limitado para eventos pendientes de
transmisión cuando falle temporalmente la conexión.

Cada evento conservará su eventId original.

El buffer deberá tener límites de tamaño y caducidad,
no almacenar información sensible y eliminar únicamente
los eventos cuya recepción se haya confirmado.

Esta mejora corresponde a la capa de captura y queda fuera
de la implementación del pipeline de negocio.

### 12.9 Reintento de transmisión

El receptor actual admite lotes de hasta 20 eventos y devuelve
received, stored y rejected.

Un error de red, HTTP 503 o una respuesta 429 permitirán
un reintento con espera progresiva.

Un evento rechazado por incumplir el contrato no deberá
reintentarse sin corregirlo.

La respuesta actual no permite identificar individualmente
qué eventos de un lote parcial fueron almacenados.

Para garantizar reintentos seguros se propone, como mejora
separada de la captura, confirmar cada eventId y reconocer
los eventos previamente almacenados.

### 12.10 Corridas concurrentes

Se utilizará un bloqueo de ejecución por semana para evitar
que una corrida programada y otra manual procesen
simultáneamente el mismo periodo.

Se propone un advisory lock de PostgreSQL mantenido durante
el procesamiento completo de la semana.

El constraint único de destino será una segunda protección
frente a duplicados.

Si el bloqueo no está disponible, la nueva ejecución
registrará el conflicto y no iniciará una carga concurrente.

## 13. Plan de validación

Durante las siguientes fases se comprobará:

- Cálculo correcto de los cinco KPIs.
- Separación de los importes en COP y USD.
- Ratio de merma igual a cero cuando no existan compras
  y los datos estén completos.
- Ausencia de duplicados al ejecutar dos veces la misma semana.
- Recuperación después de un fallo de carga.
- Actualización correcta ante eventos tardíos.
- Continuidad del flow cuando falle la tarea opcional.
- Registro de metadata de cada ejecución.
- Respuesta correcta de los tres endpoints.
- Cobertura de los 14 locales.
- Detección de eventos sin costo monetario.
- Conservación del reporte técnico existente.

## 14. Alcance y conclusión

Este diseño permite transformar la telemetría de Brasaland
en información de negocio para la dirección.

La arquitectura mantiene separados los reportes técnicos
y los indicadores semanales de desempeño.

No se modificará services/telemetry/analysis.py ni el
endpoint GET /telemetry/report.

telemetry_events será exclusivamente una fuente de lectura
para el pipeline.

Los resultados se publicarán en
reporting.weekly_location_performance y se expondrán
mediante services/reporting/.

La implementación con Prefect y las pruebas de ejecución
corresponden a las siguientes fases del proyecto.
