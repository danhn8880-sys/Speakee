# 🎙️ Pronunciation Assessment API

AI-powered pronunciation assessment service using Wav2Vec2 model.

---

## 🚀 Quick Start

### Using Docker (Recommended)

```bash
# Build image
docker build -t pronunciation-api .

# Run container
docker run -d \
  -p 8001:8001 \
  --name pronunciation \
  -v pronunciation-cache:/app/.cache/pronunciation \
  pronunciation-api

# Check health
curl http://localhost:8001/health
```

### Local Development with UV (Recommended)

```bash
# Install UV (if not already installed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Sync dependencies from pyproject.toml (auto creates venv)
uv sync

# Run service
uv run uvicorn pronunciation_api:app --host 0.0.0.0 --port 8001 --reload
```

**Add new dependencies:**
```bash
uv add package-name
```

### Alternative: Traditional pip

```bash
# Install from requirements.txt (if you prefer pip)
pip install -r requirements.txt
uvicorn pronunciation_api:app --host 0.0.0.0 --port 8001 --reload
```

---

## 📡 API Endpoints

### Health Check
```bash
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "model_loaded": true
}
```

### Assess Pronunciation
```bash
POST /assess
```

**Request:**
- `audio` (file): Audio file (WAV/MP3)
- `transcript` (string): Expected text

**Example:**
```bash
curl -X POST http://localhost:8001/assess \
  -F "audio=@recording.wav" \
  -F "transcript=Hello world"
```

**Response:**
```json
{
  "success": true,
  "overall_score": 95.5,
  "error_description": "Excellent pronunciation!",
  "processing_time": 0.45
}
```

---

## 🔧 Configuration

### Environment Variables (`.env`)

```bash
MODEL_NAME=facebook/wav2vec2-base-960h
TRANSFORMERS_CACHE=/app/.cache/pronunciation
DEVICE=cpu
LOG_LEVEL=INFO
```

### Model Information
- **Model**: Wav2Vec2 (Facebook AI)
- **Size**: ~360MB
- **Language**: English
- **Sample Rate**: 16kHz

---

## 📊 Resource Requirements

- **Memory**: 2-4GB RAM
- **CPU**: 2+ cores recommended
- **Disk**: 2GB (for model cache)
- **GPU**: Optional (CUDA support available)

---

## 🐛 Troubleshooting

### Model not loading
```bash
# Check cache directory
ls -la .cache/pronunciation/

# Clear cache and retry
rm -rf .cache/pronunciation/*
```

### Audio format issues
```bash
# Convert to WAV 16kHz mono
ffmpeg -i input.mp3 -ar 16000 -ac 1 output.wav
```

### Port already in use
```bash
# Use different port
uvicorn pronunciation_api:app --port 8002
```

---

## 📝 API Documentation

Interactive API docs available at:
- Swagger UI: http://localhost:8001/docs
- ReDoc: http://localhost:8001/redoc

---

## 🔗 Integration Example

```python
import requests

def assess_pronunciation(audio_path, transcript):
    with open(audio_path, 'rb') as f:
        response = requests.post(
            'http://localhost:8001/assess',
            files={'audio': f},
            data={'transcript': transcript}
        )
    return response.json()

result = assess_pronunciation('audio.wav', 'Hello world')
print(f"Score: {result['overall_score']}")
```

---

**Last Updated:** 2025-11-27
