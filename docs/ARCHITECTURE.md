# AI English Learning System - Architecture Walkthrough

## Overview
Hệ thống AI English Learning là một nền tảng học tiếng Anh tích hợp AI với các tính năng:
- **Speech-to-Text (STT)**: Chuyển đổi giọng nói thành văn bản
- **Text-to-Speech (TTS)**: Tạo giọng nói từ văn bản
- **Pronunciation Assessment**: Đánh giá phát âm

---

## System Architecture

### Microservices Components

```mermaid
graph TB
    subgraph "Frontend"
        WEB[english-ai-web<br/>Next.js UI<br/>Port: 3030]
    end
    
    subgraph "Backend Services"
        API[english-ai-api<br/>FastAPI Backend<br/>Port: 5055]
        WORKER[english-ai-worker<br/>Celery Worker]
        ORCH[ai-orchestrator<br/>AI Service<br/>Port: 5056]
    end
    
    subgraph "AI Infrastructure"
        TRITON[triton-server<br/>Triton Inference<br/>Ports: 8001, 8002]
        ASR[asr_wav2vec2<br/>ONNX Model]
        TTS[tts_chatterbox<br/>Python Backend]
    end
    
    subgraph "Data Layer"
        PG[(postgres<br/>Port: 6010)]
        REDIS[(redis<br/>Port: 6379)]
        MINIO[(minio<br/>Ports: 9010, 9011)]
    end
    
    WEB --> API
    API --> WORKER
    API --> ORCH
    WORKER --> REDIS
    WORKER --> PG
    WORKER --> MINIO
    ORCH --> TRITON
    TRITON --> ASR
    TRITON --> TTS
    API --> PG
    API --> REDIS
    API --> MINIO
```

---

## AI Model Serving with Triton

### Triton Architecture

**Triton Inference Server** là core của AI infrastructure, serving 2 models:

#### 1. `asr_wav2vec2` (Speech-to-Text)
- **Backend**: ONNX Runtime
- **Model Type**: Wav2Vec2 for phonetic transcription
- **Model File**: `model_repository/asr_wav2vec2/1/model.onnx` (1.2GB)
- **Input**: Audio waveform (FP32)
- **Output**: Logits (phoneme probabilities)
- **Hardware**: GPU (CUDA)

#### 2. `tts_chatterbox` (Text-to-Speech)
- **Backend**: Python
- **Model Type**: ChatterboxTTS by Resemble AI
- **Dependencies**: PyTorch, librosa, transformers, resemble-perth
- **Input**: Text (string)
- **Output**: Audio waveform (FP32)
- **Hardware**: GPU (CUDA)

### Model Repository Structure

```
model_repository/
├── asr_wav2vec2/
│   ├── config.pbtxt          # Triton config
│   └── 1/
│       └── model.onnx        # ONNX model weights
│
└── tts_chatterbox/
    ├── config.pbtxt          # Triton config
    └── 1/
        ├── model.py          # Triton Python backend interface
        ├── inferrence.py     # ChatterboxInference wrapper
        └── src/              # ChatterboxTTS source code
            └── chatterbox/
                ├── tts.py
                ├── models/   # ⚠️ Must be included in Docker image
                └── ...
```

---

## Data Flow

### STT Request Flow
```
User Audio → ai-orchestrator:5056/stt
          ↓
  TritonClient (gRPC:8001)
          ↓
  asr_wav2vec2 model
          ↓
  Phoneme logits → Text transcription
```

### TTS Request Flow
```
User Text → ai-orchestrator:5056/tts/synthesize
         ↓
  TritonClient (gRPC:8001)
         ↓
  tts_chatterbox model
         ↓
  ChatterboxInference.generate()
         ↓
  Audio waveform (22kHz) → WAV file
```

### Pronunciation Assessment Flow
```
User Audio + Reference Text → ai-orchestrator:5056/pronunciation
                            ↓
                  TritonClient (asr_wav2vec2)
                            ↓
                  Phoneme-level alignment
                            ↓
                  Pronunciation scoring
```

---

## Docker Build Strategy

### Multi-stage Build for Triton

**Philosophy**: Tách biệt build dependencies và runtime, giảm kích thước image cuối cùng.

#### Stage 1: Builder
```dockerfile
FROM nvcr.io/nvidia/tritonserver:24.12-py3 AS builder

# Install build tools
RUN apt-get install gcc g++ make

# Install uv for fast dependency management
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Copy chatterbox source
COPY tts/chatterbox /tmp/chatterbox

# Create venv and install dependencies
RUN uv venv /app/.venv && \
    . /app/.venv/bin/activate && \
    uv pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu124 && \
    uv pip install /tmp/chatterbox huggingface-hub
```

**Why `uv`?**
- ⚡ 10-100x faster than `pip`
- 📦 Deterministic installs with lockfile support
- 🔒 Secure resolution with integrity checks

#### Stage 2: Runtime
```dockerfile
FROM nvcr.io/nvidia/tritonserver:24.12-py3

# Install only runtime libraries
RUN apt-get install libsndfile1 ffmpeg espeak-ng

# Copy pre-built venv from builder
COPY --from=builder /app/.venv /app/.venv

# Copy model repository into image (not mounted!)
COPY model_repository /models

ENV PATH="/app/.venv/bin:$PATH"
```

**Key Decision: Copy vs Mount**
- ❌ **Mount** (`volumes: ./ai/model_repository:/models`):
  - ✅ Hot reload during development
  - ❌ Python imports fail (dependencies not in sys.path)
  - ❌ Thư mục `src/chatterbox/models/` bị loại trừ bởi `.dockerignore`

- ✅ **Copy** (`COPY model_repository /models`):
  - ✅ All code and dependencies in same image
  - ✅ Reproducible deployments
  - ✅ No dependency path issues
  - ❌ Requires rebuild on code changes

---

## Critical `.dockerignore` Configuration

**Problem**: `.dockerignore` với `**/models/` loại trừ **TẤT CẢ** thư mục tên `models`:
```
# ❌ BAD: Excludes src/chatterbox/models/ too!
**/models/
```

**Solution**: Chỉ loại trừ root-level `/models`:
```
# ✅ GOOD: Only excludes /models at root
/models/

# ✅ Also exclude model_repository only when NOT building Triton
# (This is handled by context-specific .dockerignore in ./ai/)
```

---

## Troubleshooting Journey

### Issue 1: Missing Python Dependencies
**Error**:
```
ModuleNotFoundError: No module named 'loguru'
```

**Root Cause**: Triton image chỉ có PyTorch, thiếu các dependencies của ChatterboxTTS.

**Fix**: Install dependencies từ `pyproject.toml` trong builder stage.

---

### Issue 2: Dependencies Not Accessible
**Error**:
```
ModuleNotFoundError: No module named 'src.chatterbox'
```

**Root Cause**: Model repository được mount từ host, nhưng Python dependencies ở trong image's `.venv`. Triton Python backend không tự động thêm `/app/.venv/lib/python3.x/site-packages` vào `sys.path`.

**Fix**: Copy toàn bộ model repository vào image thay vì mount.

---

### Issue 3: Missing `src/chatterbox/models/` Directory
**Error**:
```
ModuleNotFoundError: No module named 'src.chatterbox.models'
```

**Root Cause**: `.dockerignore` có `**/models/` loại trừ tất cả thư mục tên `models`, kể cả `src/chatterbox/models/` chứa code quan trọng.

**Fix**: Sửa `.dockerignore` thành `/models/` để chỉ loại trừ root-level.

---

## Verification & Monitoring

### Health Checks

**Triton Server**:
```bash
# Check model status
docker exec trident-server curl localhost:8000/v2/models/stats

# Expected output: Both models with "READY" status
{
  "model_stats": [
    {"name": "asr_wav2vec2", "version": "1", ...},
    {"name": "tts_chatterbox", "version": "1", ...}
  ]
}
```

**AI Orchestrator**:
```bash
curl http://localhost:5056/

# Expected output:
{
  "service": "Unified AI Orchestration Service",
  "status": "online",
  "triton_status": "connected"
}
```

### Common Issues

**1. Triton keeps restarting**
```bash
docker logs trident-server | grep -i error
```
- Check for "failed to load" messages
- Verify GPU driver compatibility
- Check model repository structure

**2. Model load failure**
```bash
docker logs trident-server | grep "UNAVAILABLE"
```
- Missing dependencies in Python backend
- Incorrect model file paths
- GPU out of memory

**3. Connection refused from ai-orchestrator**
```bash
docker exec ai-orchestrator curl triton-server:8001
```
- Check network connectivity
- Verify Triton gRPC port (8001)
- Ensure Triton finished startup

---

## Performance Considerations

### GPU Memory Allocation
- Triton CUDA pool: 67MB (`cuda_memory_pool_byte_size`)
- Model weights loaded on-demand
- Expected usage:
  - `asr_wav2vec2`: ~1.5GB VRAM
  - `tts_chatterbox`: ~4GB VRAM (PyTorch + model)

### Build Time Optimization
- **Use Docker BuildKit cache**: Previous layers cached between builds
- **`uv` for Python deps**: ~10x faster than pip
- **Multi-stage build**: Only runtime deps in final image
- **Typical build times**:
  - Full rebuild: ~15 minutes (dependency installation)
  - Incremental: ~2 minutes (cached layers)

---

## Summary

✅ **What We Achieved**:
1. Fixed Triton server to successfully load both AI models
2. Optimized Docker build with multi-stage + `uv`
3. Resolved Python dependency accessibility issues
4. Created reproducible, production-ready deployment

🔑 **Key Learnings**:
- Copy model repository into image for production
- Use context-specific `.dockerignore` carefully
- Multi-stage builds reduce final image size
- `uv` significantly speeds up Python installs
- Triton Python backend requires all dependencies in image

📊 **Final Status**:
- ✅ `asr_wav2vec2`: READY (ONNX, 1.2GB)
- ✅ `tts_chatterbox`: READY (Python + PyTorch, ~5GB)
- ✅ `ai-orchestrator`: Connected to Triton
- ✅ All services healthy and operational
