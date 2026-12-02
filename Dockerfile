# analyst-agent: the API and the built web UI in one image.
#
#   docker build -t analyst-agent .
#   docker compose up                   # with Postgres + pgvector (see docker-compose.yml)
#
# Stage 1 builds the React UI. Stage 2 installs the Python package with the `serve` extra
# (onnxruntime for the BGE embedder, no torch) and downloads the pinned BGE ONNX model, so
# the container needs no network at runtime except the Anthropic API.

FROM node:25-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web/ ./
RUN npm run build


FROM python:3.12-slim AS app
COPY --from=ghcr.io/astral-sh/uv:0.13.8 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH=/opt/venv/bin:$PATH \
    HF_HOME=/opt/hf \
    HF_HUB_DISABLE_TELEMETRY=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app

# dependencies first (cached unless the lock changes)
COPY pyproject.toml uv.lock README.md LICENSE ./
RUN uv sync --frozen --no-dev --extra serve --no-install-project

COPY alembic.ini ./
COPY analyst/ analyst/
COPY data/universe.csv data/prices.csv data/
COPY evals/baseline/summary.json evals/baseline/
COPY evals/recordings/smoke.json evals/recordings/
RUN uv sync --frozen --no-dev --extra serve

# the embedding model, pinned (analyst.retrieval.embed.DEFAULT_REVISION)
RUN python -c "from analyst.retrieval.embed import OnnxEmbedder; OnnxEmbedder().embed_query('warm up')" \
    && chmod -R a+rX /opt/hf

COPY --from=web /web/dist web/dist

RUN useradd --create-home --uid 10001 app && mkdir -p output && chown app output
USER app
ENV HF_HUB_OFFLINE=1
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s CMD python -c "import urllib.request,os; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\",\"8000\")}/health', timeout=4)"
CMD ["python", "-m", "analyst.api", "--host", "0.0.0.0", "--migrate", "--seed-if-empty"]
