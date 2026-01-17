# syntax=docker/dockerfile:1

# ============================================
# Stage 1: Builder - building application
# ============================================
# Use uv's managed Python image for the builder
FROM ghcr.io/astral-sh/uv:python3.11-bookworm-slim AS builder

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_CACHE_DIR=/root/.cache/uv

# Install curl here for use in healthchecks later
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install dependencies first (utilizing cache)
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --frozen --no-install-project --no-dev

# Copy the project content
COPY pyproject.toml uv.lock ./
COPY tass ./tass
COPY README.md LICENSE ./
COPY .streamlit/ .streamlit/

# Sync the project (installs the package itself)
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev

# ============================================
# Stage 2: Backend Runtime - FastAPI
# ============================================
FROM builder AS backend

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH" \
    BACKEND_PORT=8000

RUN useradd -m -u 1000 appuser
USER appuser

EXPOSE ${BACKEND_PORT}

HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:${BACKEND_PORT}/docs || exit 1

CMD ["sh", "-c", "uvicorn tass.app.backend.main:app --host 0.0.0.0 --port ${BACKEND_PORT}"]

# ============================================
# Stage 3: Frontend Runtime - Streamlit
# ============================================
FROM builder AS frontend

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH" \
    STREAMLIT_PORT=8501 \
    STREAMLIT_SERVER_ADDRESS=0.0.0.0

RUN useradd -m -u 1000 appuser

# Ensure permissions for .streamlit
USER root
RUN chown -R appuser:appuser /app/.streamlit
USER appuser

EXPOSE ${STREAMLIT_PORT}

HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:${STREAMLIT_PORT}/_stcore/health || exit 1

CMD ["sh", "-c", "streamlit run tass/app/frontend/SkyFinder.py --server.port=${STREAMLIT_PORT} --server.address=0.0.0.0"]
