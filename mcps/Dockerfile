FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.7 /uv /usr/local/bin/uv

WORKDIR /app

COPY pyproject.toml uv.lock ./

RUN uv sync --locked --no-dev --no-install-project

COPY mcps/ ./mcps/
COPY services/ ./services/
COPY packages/ ./packages/

ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONPATH=/app

EXPOSE 8001

CMD ["uvicorn", "mcps.brasaland.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8001"]
