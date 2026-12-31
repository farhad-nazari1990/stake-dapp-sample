FROM ghcr.io/astral-sh/uv:0.9.18@sha256:5713fa8217f92b80223bc83aac7db36ec80a84437dbc0d04bbc659cae030d8c9 AS uv
FROM python:3.12.12-slim-bookworm@sha256:593bd06efe90efa80dc4eee3948be7c0fde4134606dd40d8dd8dbcade98e669c AS dependencies
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app/backend
ENV UV_PYTHON_DOWNLOADS=never
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

FROM python:3.12.12-slim-bookworm@sha256:593bd06efe90efa80dc4eee3948be7c0fde4134606dd40d8dd8dbcade98e669c
RUN groupadd --gid 10001 fin && useradd --uid 10001 --gid 10001 --no-create-home fin \
    && install -d -o fin -g fin -m 0750 /data \
    && install -o fin -g fin -m 0640 /dev/null /data/.fin-volume
WORKDIR /app
COPY --from=dependencies /app/backend/.venv /app/backend/.venv
COPY backend/src /app/backend/src
COPY backend/alembic /app/backend/alembic
COPY scripts/fin/sqlite-copy.py /app/sqlite-copy.py
ENV PATH=/app/backend/.venv/bin:$PATH \
    PYTHONPATH=/app/backend/src \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FIN_ROOT=/app
USER 10001:10001
