# Backend image: FastAPI API (and, from M1 PR 4, the worker via a different command).
# The uv tool image is its own named stage so that Dependabot (which reads FROM lines, not
# COPY --from) can propose updates for it.
FROM astral/uv:0.12 AS uv

FROM python:3.14-slim AS build
COPY --from=uv /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
# Install dependencies first (cached layer), then the project itself.
COPY services/api/pyproject.toml services/api/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY services/api/ ./
RUN uv sync --frozen --no-dev

FROM python:3.14-slim AS runtime
RUN useradd --create-home --uid 10001 app \
 && mkdir -p /data/storage && chown app:app /data/storage  # uploaded files (ADR-0012)
COPY --from=build --chown=app:app /app /app
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
WORKDIR /app
USER app
EXPOSE 8000
# --no-proxy-headers: never rewrite the client address from X-Forwarded-For (anyone can send it);
# the trusted client-IP header is handled in core/clientip.py (ADR-0014).
CMD ["uvicorn", "qbank.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--no-proxy-headers"]

# The sandboxed document worker (ADR-0024, ADR-0028): this image plus LibreOffice, which turns old Word
# files (.doc) into PDF. Only the ingest-worker service builds this target, so the API and the worker stay
# small and carry no office program. `--no-install-recommends` keeps it to the Writer part and a few fonts.
FROM runtime AS ingest
USER root
RUN apt-get update \
 && apt-get install -y --no-install-recommends libreoffice-writer fonts-dejavu-core fonts-liberation \
 && rm -rf /var/lib/apt/lists/*
USER app

# Last on purpose: a build without --target (the API, the worker, the migrations) gets the plain image.
FROM runtime AS default
