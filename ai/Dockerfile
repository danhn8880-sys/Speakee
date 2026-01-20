# ============================================
# Pure Triton Server - Optimized Multi-Stage Build
# All AI logic in Triton Python backend models
# ============================================

# Stage 1: Build Dependencies with Layer Caching
FROM nvcr.io/nvidia/tritonserver:24.12-py3 AS builder

WORKDIR /app

# Install build dependencies (cached layer)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    make \
    && rm -rf /var/lib/apt/lists/*

# Install uv (cached layer)
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Create venv early (cached layer)
RUN uv venv /app/.venv

# Install PyTorch FIRST (largest, changes least often - cached layer)
RUN . /app/.venv/bin/activate && \
    uv pip install --no-cache \
        torch~=2.6.0 \
        torchaudio~=2.6.0 \
        --index-url https://download.pytorch.org/whl/cu124

# Copy chatterbox source from model_repository (consolidated location)
COPY model_repository/tts_chatterbox/chatterbox_src /tmp/chatterbox

# Install remaining dependencies (librosa comes from chatterbox-tts)
RUN . /app/.venv/bin/activate && \
    uv pip install --no-cache \
        /tmp/chatterbox \
        transformers~=4.46.3 \
        soundfile~=0.12.1 \
        g2p-en~=2.1.0 \
        phonemizer~=3.2.1 \
        loguru~=0.7.0

# ============================================
# Stage 2: Slim Runtime
# ============================================
FROM nvcr.io/nvidia/tritonserver:24.12-py3

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH="/models" \
    TRANSFORMERS_CACHE="/app/.cache/huggingface" \
    HF_HOME="/app/.cache/huggingface" \
    OMP_NUM_THREADS=4 \
    MKL_NUM_THREADS=4

WORKDIR /models

# Install ONLY runtime dependencies (minimal)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libsndfile1 \
    ffmpeg \
    espeak-ng \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Copy virtualenv from builder
COPY --from=builder /app/.venv /app/.venv

# Model repository will be mounted via volume (see docker-compose.yml)

# Expose Triton ports
EXPOSE 8000 8001 8002

# Healthcheck for Triton readiness
HEALTHCHECK --interval=30s --timeout=10s --retries=3 --start-period=120s \
    CMD curl -f http://localhost:8000/v2/health/ready || exit 1

# Start Triton server with optimizations
CMD ["tritonserver", \
     "--model-repository=/models", \
     "--log-verbose=1", \
     "--log-info=true", \
     "--allow-metrics=true", \
     "--allow-gpu-metrics=true", \
     "--allow-cpu-metrics=true", \
     "--metrics-port=8002", \
     "--strict-model-config=false", \
     "--backend-config=python,shm-default-byte-size=16777216", \
     "--backend-config=python,default-max-batch-size=16"]


