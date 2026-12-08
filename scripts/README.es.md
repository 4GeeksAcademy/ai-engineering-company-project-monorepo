# Carpeta `scripts`

Esta carpeta contiene **scripts auxiliares** del monorepo: automatizaciones de desarrollo, utilidades de mantenimiento, tareas repetitivas (setup, lint, migraciones, generación de datos, etc.) y tooling interno.

- **Propósito principal**: agrupar herramientas de soporte que no pertenecen a una app/agente/pipeline específico, pero facilitan el trabajo del equipo.
- **Recomendación**: documenta cada script (qué hace, parámetros, requisitos, ejemplos de uso) y procura que sean reproducibles (y seguros) en distintos entornos.

## Exportación nocturna (DEV-53)

`scripts/nightly_export.py` es un proceso independiente de FastAPI. Exporta la jornada anterior en UTC desde `telemetry_events` a `data/raw/telemetry_YYYY-MM-DD.csv`, registra el bloqueo y estado en `job_runs` y ejecuta el pipeline existente mediante un subprocess.

```bash
TARGET_DATE=2026-12-04 python scripts/nightly_export.py
```

Sin `TARGET_DATE`, el proceso usa el día anterior en UTC. El cron diario se ejecuta a las 02:00 UTC.
