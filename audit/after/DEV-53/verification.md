# DEV-53: verificación final de procesos en segundo plano

## Resultado

- Suite DEV-53: `15 passed in 1.86s`.
- Suite Hito 6: `9 passed in 2.00s` en ejecución separada.
- Concurrencia PostgreSQL: dos claims simultáneos devolvieron `[False, True]`.
- PostgreSQL real: target `2030-01-02` quedó `completed`; target `2030-01-03` quedó `failed`.
- Docker Compose: configuración válida mediante `docker compose config --quiet`.

## Evidencias

- Ejecución exitosa: `success.log`
- Ejecución bloqueada/idempotente: `blocked.log`
- Ejecución fallida: `failed.log`
- Primeras filas sintéticas del CSV: `csv-first-rows.csv`
- CSV completo generado: `data/raw/telemetry_2030-01-02.csv`

Todas las filas documentadas son sintéticas y contienen `synthetic=true`.

## Matriz de requisitos

1. Script independiente de FastAPI: aprobado.
2. Script ubicado en `scripts/nightly_export.py`: aprobado.
3. Tabla `job_runs`: aprobada.
4. Migración SQL versionada: aprobada.
5. Índice compuesto por `job_name,target_date`: aprobado.
6. Restricción única por `job_name,target_date`: aprobada.
7. Restricción de estados permitidos: aprobada.
8. Módulo `services/job_runner`: aprobado.
9. API de estado con `pending`, `processing`, `completed`, `failed`: aprobada.
10. Bloqueo atómico con `FOR UPDATE`/unicidad: aprobado.
11. Concurrencia real probada en PostgreSQL: aprobada.
12. Idempotencia por `target_date`: aprobada.
13. `completed` impide reejecución: aprobado.
14. `processing` impide reejecución: aprobado.
15. `failed` permite reintento controlado: aprobado.
16. `TARGET_DATE` opcional: aprobado.
17. Fecha por defecto: ayer UTC: aprobada.
18. Validación de formato ISO `YYYY-MM-DD`: aprobada.
19. Exportación UTC de `telemetry_events`: aprobada.
20. CSV generado en `data/raw/`: aprobado.
21. Nombre de archivo por fecha: aprobado.
22. Subprocess ejecuta el pipeline existente: aprobado.
23. Ruta del pipeline y argumentos semana lunes: aprobados.
24. Captura de excepciones del proceso: aprobada.
25. Transición terminal a `failed`: aprobada.
26. Transición terminal a `completed`: aprobada.
27. Cron diario efectivo a las 02:00 UTC: aprobado.
28. Servicio Docker separado para cron: aprobado.
29. Logs con timestamp, job y estado: aprobados.
30. Pruebas y documentación específicas: aprobadas.

## Advertencias SQLAlchemy/SQLite

Las dos advertencias iniciales se originaban en la DB-API SQLite al recibir objetos `datetime` timezone-aware en consultas SQL de texto. No indicaban corrupción ni pérdida de filas. Se corrigió el exportador: SQLite recibe cadenas ISO y PostgreSQL conserva objetos timezone-aware.

La comprobación final ejecuta sin advertencias.
