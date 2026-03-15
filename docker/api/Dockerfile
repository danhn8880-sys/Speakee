# Stage 1: Builder Stage
FROM python:3.12-slim AS builder

# Set working directory
WORKDIR /app

# Install build dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev && \
    rm -rf /var/lib/apt/lists/*

# Install uv for faster dependency management
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Copy dependency files
COPY pyproject.toml uv.lock ./

# Create virtual environment and install dependencies from pyproject.toml
RUN uv venv /app/.venv && \
    uv sync --no-dev --locked

# Stage 2: Final Runtime Image
FROM python:3.12-slim

# Set working directory
WORKDIR /app

# Install runtime dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    libpq5 \
    ffmpeg && \
    rm -rf /var/lib/apt/lists/*

# Copy virtual environment from builder
COPY --from=builder /app/.venv /app/.venv

# Copy application code
COPY api ./api
COPY module ./module
COPY settings.py ./
COPY alembic.ini ./
COPY static ./static
COPY templates ./templates

# Set environment variables
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH="/app:$PYTHONPATH" \
    PYTHONUNBUFFERED=1

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

# Create a non-root user for security and to match host permissions
# Use UID 1000 which is common for the first user on Linux hosts
RUN groupadd -g 1000 appgroup && \
    useradd -u 1000 -g appgroup -m -s /bin/bash appuser

# Create logs directory and set ownership
RUN mkdir -p /app/logs && chown -R appuser:appgroup /app/logs

# Switch to non-root user
USER appuser

# Run the application with Gunicorn (multi-worker support)
# Workers = 2 * CPU cores + 1 (recommended), adjust via WORKERS env variable
CMD ["gunicorn", "api.main:app", "-w", "13", "-k", "uvicorn.workers.UvicornWorker", "-b", "0.0.0.0:8000"]