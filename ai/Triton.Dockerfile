# Stage 1: Build
FROM nvcr.io/nvidia/tritonserver:24.12-py3 AS builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    make \
    && rm -rf /var/lib/apt/lists/*

# Install uv for fast dependency management
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Copy chatterbox source to install dependencies
COPY tts/chatterbox /tmp/chatterbox

# Install PyTorch and other dependencies needed for Python backend models
# We use --index-url for torch to ensure CUDA compatibility
RUN uv venv /app/.venv && \
    . /app/.venv/bin/activate && \
    uv pip install --no-cache torch torchaudio --index-url https://download.pytorch.org/whl/cu124 && \
    uv pip install --no-cache /tmp/chatterbox huggingface-hub transformers

# Stage 2: Runtime
FROM nvcr.io/nvidia/tritonserver:24.12-py3

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# Install runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libsndfile1 \
    ffmpeg \
    espeak-ng \
    && rm -rf /var/lib/apt/lists/*

# Copy virtualenv from builder
COPY --from=builder /app/.venv /app/.venv

# Copy model repository into image
COPY model_repository /models
