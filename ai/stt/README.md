# 🎤 Speech-to-Text (STT) API

AI-powered speech transcription service using OpenAI Whisper model.

---

## 🚀 Quick Start

### Using Docker (Recommended)

```bash
# Build image
docker build -t stt-api .

# Run container
docker run -d \
  -p 8002:8002 \
  --name stt \
  -v stt-cache:/app/.cache/stt \
  stt-api

# Check health
curl http://localhost:8002/health
```

### Local Development with UV (Recommended)

```bash
# Install UV (if not already installed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Sync dependencies from pyproject.toml (auto creates venv)
uv sync

# Run service
uv run uvicorn stt_api:app --host 0.0.0.0 --port 8002 --reload
```

**Add new dependencies:**
```bash
uv add package-name
```

### Alternative: Traditional pip

```bash
# Install from requirements.txt (if you prefer pip)
pip install -r requirements.txt
uvicorn stt_api:app --host 0.0.0.0 --port 8002 --reload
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

### Transcribe Audio
```bash
POST /transcribe
```

**Request:**
- `audio` (file): Audio file (WAV/MP3/M4A)
- `language` (string, optional): Language code (default: `en`)

**Supported Languages:**
- `en` - English
- `vi` - Vietnamese
- `zh` - Chinese
- `ja` - Japanese
- `ko` - Korean
- `fr` - French
- `es` - Spanish
- `de` - German
- And 90+ more languages

**Example:**
```bash
# English
curl -X POST http://localhost:8002/transcribe \
  -F "audio=@recording.wav" \
  -F "language=en"

# Vietnamese
curl -X POST http://localhost:8002/transcribe \
  -F "audio=@recording.wav" \
  -F "language=vi"
```

**Response:**
```json
{
  "success": true,
  "text": "Hello world, this is a test.",
  "language": "en",
  "processing_time": 1.23
}
```

---

## 🔧 Configuration

### Environment Variables (`.env`)

```bash
MODEL_NAME=openai/whisper-base
TRANSFORMERS_CACHE=/app/.cache/stt
DEVICE=cpu
LANGUAGE=en
LOG_LEVEL=INFO
```

### Model Options

| Model | Size | Speed | Accuracy |
|-------|------|-------|----------|
| tiny | 39MB | Very Fast | Good |
| base | 74MB | Fast | Better |
| small | 244MB | Medium | Great |
| medium | 769MB | Slow | Excellent |
| large | 1550MB | Very Slow | Best |

---

## 📊 Resource Requirements

- **Memory**: 1.5-3GB RAM (base model)
- **CPU**: 2+ cores recommended
- **Disk**: 1-2GB (for model cache)
- **GPU**: Optional (10x faster with CUDA)

---

## 🐛 Troubleshooting

### Model not loading
```bash
# Check cache
ls -la .cache/stt/

# Clear and redownload
rm -rf .cache/stt/*
```

### Audio format not supported
```bash
# Convert to WAV
ffmpeg -i input.mp3 -ar 16000 output.wav
```

### Slow transcription
```bash
# Use smaller model
MODEL_NAME=openai/whisper-tiny

# Or use GPU
DEVICE=cuda
```

---

## 📝 API Documentation

Interactive API docs:
- Swagger UI: http://localhost:8002/docs
- ReDoc: http://localhost:8002/redoc

---

## 🔗 Integration Example

```python
import requests

def transcribe_audio(audio_path, language='en'):
    with open(audio_path, 'rb') as f:
        response = requests.post(
            'http://localhost:8002/transcribe',
            files={'audio': f},
            data={'language': language}
        )
    return response.json()

# English
result = transcribe_audio('english.wav', 'en')
print(f"Text: {result['text']}")

# Vietnamese
result = transcribe_audio('vietnamese.wav', 'vi')
print(f"Text: {result['text']}")
```

---

## 🌍 Language Detection

Whisper can auto-detect language if not specified:

```bash
curl -X POST http://localhost:8002/transcribe \
  -F "audio=@unknown_language.wav"
```

---

**Last Updated:** 2025-11-27
