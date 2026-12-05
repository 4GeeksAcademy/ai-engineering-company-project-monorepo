#!/usr/bin/env python3
import logging
import sys

from services.database import get_engine
from services.job_runner import (
    JOB_NAME,
    claim_job,
    export_telemetry_csv,
    log_job_status,
    run_existing_pipeline,
    target_date_from_env,
    update_job_status,
)


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    target_date = target_date_from_env()
    log_job_status(JOB_NAME, "pending", target_date)
    engine = get_engine()

    if not claim_job(engine, JOB_NAME, target_date):
        log_job_status(JOB_NAME, "skipped", target_date,
                       "already processing or completed")
        return 0

    log_job_status(JOB_NAME, "processing", target_date)

    try:
        csv_path = export_telemetry_csv(engine, target_date)
        log_job_status(JOB_NAME, "exported", target_date, str(csv_path))
        run_existing_pipeline(target_date)
        update_job_status(engine, JOB_NAME, target_date, "completed")
        log_job_status(JOB_NAME, "completed", target_date)
        return 0
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
        update_job_status(engine, JOB_NAME, target_date, "failed", error)
        log_job_status(JOB_NAME, "failed", target_date, error)
        logging.getLogger("nightly_export").exception("Nightly export failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
