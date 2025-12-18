# syntax=docker/dockerfile:1.4

# Stage 1: Build dependencies
FROM python:3.12-slim AS builder

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    g++ \
    make \
    python3-dev \
    libpq-dev \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

# Copy dependency files và script extract dependencies
COPY pyproject.toml uv.lock* ./
COPY scripts/extract_deps.py /tmp/extract_deps.py

# Install dependencies vào venv (KHÔNG dùng -e . để cache tốt hơn)
# Extract dependencies từ pyproject.toml và install mà không install package hiện tại
# Dùng --link-mode=copy để tránh hardlink issues và giảm dung lượng tạm thời
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=cache,target=/root/.cache/pip \
    python3 /tmp/extract_deps.py > requirements.txt && \
    uv venv /opt/venv && \
    UV_LINK_MODE=copy UV_HTTP_TIMEOUT=300 uv pip install --python /opt/venv/bin/python \
    --cache-dir /root/.cache/uv \
    --link-mode=copy \
    -r requirements.txt && \
    rm -f requirements.txt /tmp/extract_deps.py && \
    # Cleanup cache sau khi install để giảm dung lượng
    rm -rf /root/.cache/uv/archive-v0/* || true

# Copy application code (layer riêng - chỉ rebuild khi code thay đổi)
COPY . /app

# Install package hiện tại ở editable mode (sau khi có code)
# Layer này chỉ rebuild khi code thay đổi
# Đảm bảo venv tồn tại trước khi install
RUN --mount=type=cache,target=/root/.cache/uv \
    if [ ! -d "/opt/venv" ]; then uv venv /opt/venv; fi && \
    UV_LINK_MODE=copy UV_HTTP_TIMEOUT=300 uv pip install --python /opt/venv/bin/python \
    --cache-dir /root/.cache/uv \
    --link-mode=copy \
    -e .

# Stage 2: Runtime
FROM python:3.12-slim

# Prevent Python from writing .pyc files and enable unbuffered stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

# Install runtime dependencies (PostgreSQL client libraries và gosu để switch user)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    libsndfile1 \
    ffmpeg \
    gosu \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN groupadd -r appuser && useradd -r -g appuser appuser

WORKDIR /app

# Copy virtual environment from builder
COPY --from=builder --chown=appuser:appuser /opt/venv /opt/venv

# Create directories for logs, data, and cache (trước khi copy code)
RUN mkdir -p /app/logs /app/data /app/.cache/huggingface && \
    chown -R appuser:appuser /app/logs /app/data /app/.cache

# Copy application code
COPY --chown=appuser:appuser . /app

# Copy entrypoint script
COPY --chown=root:root scripts/docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

# Đảm bảo appuser có quyền ghi vào logs sau khi copy
RUN chown -R appuser:appuser /app/logs || true && \
    chmod -R 755 /app/logs || true

# Chạy với root để entrypoint có thể fix quyền khi mount volume
# Entrypoint sẽ switch sang appuser sau khi fix quyền
USER root

EXPOSE 3000

# Health check (dùng Python từ venv)
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD /opt/venv/bin/python -c "import urllib.request; urllib.request.urlopen('http://localhost:3000/health').read()" || exit 1

# Use entrypoint để fix quyền trước khi chạy
ENTRYPOINT ["/usr/local/bin/docker-entrypoint.sh"]

# Use uvicorn with workers for production
# Note: Adjust --workers based on CPU cores: (2 * cores) + 1
CMD ["/opt/venv/bin/uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "3000", "--workers", "2"]
