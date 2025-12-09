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

# Create virtual environment and install dependencies
RUN uv venv /opt/venv && \
    uv sync 

# Download NLTK data AFTER installing dependencies
RUN /opt/venv/bin/python -c "import nltk; \
    nltk.download('averaged_perceptron_tagger', download_dir='/root/nltk_data'); \
    nltk.download('averaged_perceptron_tagger_eng', download_dir='/root/nltk_data'); \
    nltk.download('punkt', download_dir='/root/nltk_data'); \
    nltk.download('wordnet', download_dir='/root/nltk_data')"

# Copy all source files
COPY . .

# Activate venv and download models at runtime (not build time to save disk space)
# RUN /opt/venv/bin/python download_models.py

# Set environment variables
ENV PATH="/opt/venv/bin:$PATH"
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app
ENV TRANSFORMERS_CACHE=/app/.cache/pronunciation
ENV HF_HOME=/app/.cache/pronunciation

# Expose port
EXPOSE 8001

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8001/health', timeout=5)"

# Run application with runtime model download
CMD python download_models.py && uvicorn pronunciation_api:app --host 0.0.0.0 --port 8001