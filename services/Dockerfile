FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app/services/api

COPY services/api/pyproject.toml services/api/uv.lock ./
RUN uv sync --frozen --no-dev

COPY services/celery_app.py services/queue_tasks.py /app/services/
COPY services/api/ ./
COPY services/reporting/ /app/services/reporting/
COPY data/pipelines/ /app/data/pipelines/
COPY data/eval/ /app/data/eval/
COPY packages/incidents-analysis/ /app/packages/incidents-analysis/

ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app:/app/services/api

EXPOSE 8000

CMD ["uv", "run", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
