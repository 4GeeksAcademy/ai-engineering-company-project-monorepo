# Brasaland — Validación del pipeline

## Pruebas realizadas

- Sintaxis de Python: correcta.
- Conexión a PostgreSQL/Supabase: correcta.
- Extracción de eventos: verificada.
- Cálculo de los cinco KPIs: verificado con datos simulados.
- Detección de costes ausentes: correcta.
- Idempotencia: dos cargas producen una sola fila sin cambios.
- Tolerancia a fallos opcionales: verificada.
- Registro de ejecuciones fallidas: verificado.
- Bloqueo de concurrencia: verificado aisladamente.
- Tres endpoints de reporting: probados, con ejecución manual simulada.

## Ejecución integral

Entorno independiente: PostgreSQL 16 mediante Docker.

Resultado: Completed.
Locales procesados: 14.
Distribución de prueba: 7 CO/COP y 7 US/USD.

Los datos utilizados son sintéticos y no representan
el catálogo oficial de Brasaland.

## Ejecución habitual

python data/pipelines/pipeline.py

Frecuencia: semanal, cada lunes.

## Limitaciones pendientes

El entorno Supabase no dispone todavía del catálogo completo
de locales ni de los costes históricos necesarios.

El pipeline impide publicar resultados incompletos.
No se han introducido eventos ficticios en Supabase.

La ejecución integral se ha validado en PostgreSQL de pruebas.
La ejecución satisfactoria con datos reales queda pendiente.

## Reproduccion de la prueba integral

1. Instalar las dependencias con uv sync.
2. Preparar una instancia independiente de PostgreSQL 16.
3. Crear la tabla de origen telemetry_events de prueba.
4. Aplicar reporting_schema.sql.
5. Cargar eventos sinteticos de 14 locales con costes.
6. Configurar la conexion exclusivamente al entorno de pruebas.
7. Ejecutar python data/pipelines/pipeline.py.
8. Verificar el estado Completed y las 14 filas de reporting.
9. Repetir la ejecucion y comprobar que no aparecen duplicados.

La prueba realizada utilizo Docker y una conexion
SQLAlchemy independiente de Supabase.

## Mejoras en la captura de costes

- Las compras transmiten el coste unitario a telemetria.
- Las mermas admiten el campo unit_cost.
- La valoracion de merma utiliza como referencia el ultimo
  precio registrado del ingrediente en el mismo local y moneda.
- Si no existe un precio verificable, no se inventa un coste.
- Compilacion Python y TypeScript correcta.
- Esquema JSON validado.
- Pruebas de telemetria: 22 superadas.

La validacion funcional de los nuevos costes queda pendiente.
Los costes historicos y el catalogo oficial siguen incompletos.

## Pruebas automaticas del pipeline

Comando de ejecucion:

uv run python -m pytest data/pipelines/test_pipeline.py -q --no-cov

Resultado: 5 pruebas superadas.

- Eliminacion de duplicados identicos.
- Deteccion de eventos contradictorios.
- Calculo del coste de compra.
- Validacion de los cinco KPIs con datos sinteticos.
- Deteccion de costes ausentes.

Las pruebas no modifican Supabase.
La cobertura global no se evalua en esta ejecucion aislada.
