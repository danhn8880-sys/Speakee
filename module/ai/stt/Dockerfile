FROM python:3.12-slim

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libsndfile1 \
    espeak-ng \
    curl \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install UV package manager (10-100x faster than pip)
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

# Copy pyproject.toml first (for Docker cache)
COPY pyproject.toml .

# Increase UV timeout for slow network
ENV UV_HTTP_TIMEOUT=600
ENV UV_PROJECT_ENVIRONMENT=/opt/venv

# Create ISOLATED virtual environment with UV and sync dependencies
RUN uv venv /opt/venv && \
    uv sync

# Copy all source files
COPY . .

# Skip model download at build time (will download at runtime)
# RUN /opt/venv/bin/python download_models.py

# Set environment variables
ENV PATH="/opt/venv/bin:$PATH"
ENV PYTHONPATH=/app
ENV TRANSFORMERS_CACHE=/app/.cache/stt
ENV HF_HOME=/app/.cache/stt
ENV PYTHONUNBUFFERED=1

EXPOSE 8002

HEALTHCHECK --interval=30s --timeout=10s --start-period=120s --retries=5 \
    CMD python -c "import requests; requests.get('http://localhost:8002/health', timeout=5)" || exit 1

# Download models at runtime, then start app
CMD python download_models.py && uvicorn stt_api:app --host 0.0.0.0 --port 8002
