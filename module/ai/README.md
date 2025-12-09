# 🤖 AI Models Microservice API

**API độc lập cho các AI models: Pronunciation Assessment, Speech-to-Text (STT), Text-to-Speech (TTS)**

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Quick Start](#-quick-start)
- [Architecture](#-architecture)
- [API Endpoints](#-api-endpoints)
- [Development Setup](#-development-setup)
- [Docker Deployment](#-docker-deployment)
- [Isolated Environments](#-isolated-environments)
- [Integration Guide](#-integration-guide)
- [API Usage Examples](#-api-usage-examples)
- [Production Deployment](#-production-deployment)
- [Troubleshooting](#-troubleshooting)

---

## 🎯 Overview

Microservices architecture cho AI models với:
- ✅ **Isolated Environments** - Mỗi model có virtual environment riêng
- ✅ **Independent Scaling** - Scale từng service độc lập
- ✅ **Zero Dependency Conflicts** - Không conflict thư viện
- ✅ **Fast Installation** - UV package manager (10-100x nhanh hơn pip)
- ✅ **Dev/Prod Parity** - Container giống nhau cho dev và production

### 📁 Project Structure

```
module/ai/
├── docker-compose.ai.yml      # Docker orchestration
├── example_integration.py     # Python client examples
├── test-api-integration.sh    # Integration test script
├── requirements-api.txt       # FastAPI dependencies
├── Makefile                   # Development commands
├── pronunciation/
│   ├── pronunciation_api.py   # API service
│   ├── Dockerfile            # Container definition
│   ├── .env                  # Configuration
│   ├── .env.example
│   ├── requirements.txt      # Dependencies
│   ├── .venv/               # Isolated venv (local)
│   └── core/                # Core pronunciation logic
├── stt/
│   ├── stt_api.py            # API service
│   ├── Dockerfile            # Container definition
│   ├── .env
│   ├── .env.example
│   ├── requirements.txt
│   ├── .venv/
│   └── openai_whisper.py    # Whisper implementation
└── tts/
    ├── tts_api.py            # API service
    ├── Dockerfile            # Container definition
    ├── .env
    ├── .env.example
    ├── requirements.txt
    ├── .venv/
    └── chatterbox/          # TTS model
```

---

## 🚀 Quick Start

### ⚡ Cách nhanh nhất để chạy

#### 1. Install UV (Package Manager)
```bash
# UV is 10-100x faster than pip
curl -LsSf https://astral.sh/uv/install.sh | sh

# Or via pip
pip install uv
```

#### 2. Setup Environment
```bash
cd /home/nguyenhuynh/Documents/english-ai/ai/module/ai

# Setup all environments and configs
make dev-setup
```

#### 3. Run Services

**Option A: Using Makefile (Recommended)**
```bash
# Install all dependencies
make install-all

# Run services (3 separate terminals)
make run-pronunciation  # Terminal 1
make run-stt           # Terminal 2
make run-tts           # Terminal 3
```

**Option B: Using Docker**
```bash
# Build and start all services
make docker-build
make docker-up

# View logs
make docker-logs
```

**Option C: Manual Run**
```bash
# Pronunciation service
cd pronunciation && source .venv/bin/activate
uvicorn module.ai.pronunciation_api:app --host 0.0.0.0 --port 8001

# STT service
cd stt && source .venv/bin/activate
uvicorn module.ai.stt_api:app --host 0.0.0.0 --port 8002

# TTS service
cd tts && source .venv/bin/activate
uvicorn module.ai.tts_api:app --host 0.0.0.0 --port 8003
```

#### 4. Test Services
```bash
# Health checks
curl http://localhost:8001/health  # Pronunciation
curl http://localhost:8002/health  # STT
curl http://localhost:8003/health  # TTS

# Run integration tests
./test-api-integration.sh
```

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────┐
│         Main Application API            │
│         (Port 8000)                     │
└──────────────┬──────────────────────────┘
               │ HTTP Calls
               │
    ┌──────────┴──────────┬─────────────┬────────────┐
    │                     │             │            │
┌───▼────────┐    ┌───────▼──────┐  ┌──▼─────────┐  │
│Pronunciation│    │     STT      │  │    TTS     │  │
│  Service    │    │   Service    │  │  Service   │  │
│ Port 8001   │    │  Port 8002   │  │ Port 8003  │  │
└─────────────┘    └──────────────┘  └────────────┘  │
                                                      │
                                         AI Microservices
                                         (Isolated Containers)
```

### Key Features
- **Isolated Virtual Environments**: Mỗi model có `.venv/` riêng
- **Separate Docker Volumes**: Cache riêng cho từng model
- **Independent Dependencies**: Không conflict giữa các thư viện
- **UV Package Manager**: Cài đặt dependencies nhanh hơn 10-100x
- **Health Monitoring**: Health check endpoints cho từng service

---

## 📡 API Endpoints

### 1. Pronunciation Assessment API
**Base URL:** `http://localhost:8001`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| POST | `/assess` | Assess pronunciation quality |

#### POST `/assess`
Assess pronunciation quality of audio against transcript.

**Request:**
- Content-Type: `multipart/form-data`
- Parameters:
  - `audio` (file, required): Audio file (wav/mp3)
  - `transcript` (string, required): Expected text

**Response:**
```json
{
  "success": true,
  "overall_score": 95.5,
  "error_description": "Excellent pronunciation!",
  "processing_time": 0.45
}
```

**cURL Example:**
```bash
curl -X POST http://localhost:8001/assess \
  -F "audio=@recording.wav" \
  -F "transcript=Hello world"
```

---

### 2. Speech-to-Text (STT) API
**Base URL:** `http://localhost:8002`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| POST | `/transcribe` | Convert speech to text |

#### POST `/transcribe`
Transcribe audio to text using Whisper model.

**Request:**
- Content-Type: `multipart/form-data`
- Parameters:
  - `audio` (file, required): Audio file
  - `language` (string, optional): Language code (default: `en`)
    - Supported: en, vi, zh, ja, ko, fr, es, de, etc.

**Response:**
```json
{
  "success": true,
  "text": "Hello world",
  "language": "en",
  "processing_time": 1.2
}
```

**cURL Example:**
```bash
curl -X POST http://localhost:8002/transcribe \
  -F "audio=@recording.wav" \
  -F "language=en"
```

---

### 3. Text-to-Speech (TTS) API
**Base URL:** `http://localhost:8003`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| POST | `/synthesize` | Convert text to speech |

#### POST `/synthesize`
Generate speech audio from text.

**Request:**
- Content-Type: `application/x-www-form-urlencoded`
- Parameters:
  - `text` (string, required): Text to convert to speech
  - `format` (string, optional): Output format (default: `wav`)
    - Supported: wav, mp3

**Response:**
- Content-Type: `audio/wav` or `audio/mpeg`
- Body: Audio file bytes

**cURL Example:**
```bash
curl -X POST http://localhost:8003/synthesize \
  -d "text=Hello world" \
  -d "format=wav" \
  -o output.wav
```

### API Documentation (Swagger UI)
- Pronunciation: http://localhost:8001/docs
- STT: http://localhost:8002/docs
- TTS: http://localhost:8003/docs

---

## 🔧 Development Setup

### Prerequisites
```bash
# Required software
- Docker 20.10+
- Docker Compose 2.0+
- UV 0.1+
- Python 3.12+

# Check versions
docker --version
docker-compose --version
uv --version
python --version
```

### Step-by-Step Setup

#### 1. Clone Repository
```bash
cd /home/nguyenhuynh/Documents/english-ai/ai/module/ai
```

#### 2. Configure Environment Variables
```bash
# Copy example env files
cp pronunciation/.env.example pronunciation/.env
cp stt/.env.example stt/.env
cp tts/.env.example tts/.env

# Edit if needed
nano pronunciation/.env
nano stt/.env
nano tts/.env
```

#### 3. Install Dependencies (Local Development)

**Option A: Install all models**
```bash
make install-all
```

**Option B: Install specific model**
```bash
make install-pronunciation
make install-stt
make install-tts
```

Each command creates isolated venv:
- `pronunciation/.venv/` - Pronunciation dependencies only
- `stt/.venv/` - STT dependencies only
- `tts/.venv/` - TTS dependencies only

#### 4. Run Services Locally

```bash
# Run all services (separate terminals)
make run-pronunciation  # Terminal 1
make run-stt           # Terminal 2
make run-tts           # Terminal 3

# Or run with uvicorn directly
cd pronunciation && source .venv/bin/activate
uvicorn module.ai.pronunciation_api:app --reload --port 8001
```

#### 5. Test Services
```bash
# Health checks
make health

# Run integration tests
./test-api-integration.sh

# Individual service tests
make test-pronunciation
make test-stt
make test-tts
```

---

## 🐳 Docker Deployment

### Build Containers
```bash
# Build all services
make docker-build

# Or build individually
docker-compose -f docker-compose.ai.yml build pronunciation
docker-compose -f docker-compose.ai.yml build stt
docker-compose -f docker-compose.ai.yml build tts
```

### Start Services
```bash
# Start all services
make docker-up
# or
docker-compose -f docker-compose.ai.yml up -d

# Check status
docker-compose -f docker-compose.ai.yml ps

# View logs
make docker-logs
# or
docker-compose -f docker-compose.ai.yml logs -f
```

### Stop Services
```bash
make docker-down
# or
docker-compose -f docker-compose.ai.yml down
```

### Docker Resource Management
```bash
# Check resource usage
docker stats ai-pronunciation ai-stt ai-tts

# View specific service logs
docker logs -f ai-pronunciation

# Restart specific service
docker restart ai-pronunciation
```

---

## 🔒 Isolated Environments

### Benefits
- ✅ **No Library Conflicts**: Mỗi model dùng version khác nhau của dependencies
- ✅ **Isolated Caches**: Model cache riêng biệt
- ✅ **Independent Updates**: Update một model không ảnh hưởng models khác
- ✅ **Faster Development**: Rebuild chỉ model thay đổi

### Environment Structure

#### Local Development
```
pronunciation/.venv/     # Pronunciation virtual environment
stt/.venv/              # STT virtual environment
tts/.venv/              # TTS virtual environment
```

#### Docker Containers
```
/opt/venv/pronunciation/  # In pronunciation container
/opt/venv/stt/           # In STT container
/opt/venv/tts/           # In TTS container
```

### Dependencies per Model

**Pronunciation (`pronunciation/requirements.txt`)**
```txt
transformers==4.35.0
torch==2.0.1
g2p-en==2.1.0
phonemizer==3.2.1
jiwer==3.0.3
librosa==0.10.1
soundfile==0.12.1
pydub==0.25.1
```

**STT (`stt/requirements.txt`)**
```txt
openai-whisper==20231117
transformers==4.35.0
torch==2.1.0
torchaudio==2.1.0
librosa==0.10.1
soundfile==0.12.1
```

**TTS (`tts/requirements.txt`)**
```txt
transformers==4.35.0
torch==2.1.0
torchaudio==2.1.0
librosa==0.10.1
soundfile==0.12.1
phonemizer==3.2.1
```

### Environment Variables

**Pronunciation (`.env`)**
```bash
MODEL_NAME=facebook/wav2vec2-base-960h
TRANSFORMERS_CACHE=/app/.cache/pronunciation
DEVICE=cpu
```

**STT (`.env`)**
```bash
MODEL_NAME=openai/whisper-base
TRANSFORMERS_CACHE=/app/.cache/stt
DEVICE=cpu
LANGUAGE=en
```

**TTS (`.env`)**
```bash
MODEL_PATH=/app/audio/chatterbox_long
TRANSFORMERS_CACHE=/app/.cache/tts
SAMPLE_RATE=16000
DEVICE=cpu
```

### Cleanup Commands
```bash
# Remove all venvs and caches
make clean-cache

# Verify setup
make health
```

---

## 🔗 Integration Guide

### Tích hợp vào Main Project


### Docker Compose Integration (Dev Environment)
```yaml
# docker-compose.dev.yml
version: '3.8'

services:
  api:
    # Your main API service
    environment:
      - AI_PRONUNCIATION_URL=http://pronunciation:8001
      - AI_STT_URL=http://stt:8002
      - AI_TTS_URL=http://tts:8003
    depends_on:
      - pronunciation
      - stt
      - tts
    networks:
      - app-network
  
  pronunciation:
    image: english-ai-pronunciation:latest
    container_name: ai-pronunciation
    networks:
      - app-network
  
  stt:
    image: english-ai-stt:latest
    container_name: ai-stt
    networks:
      - app-network
  
  tts:
    image: english-ai-tts:latest
    container_name: ai-tts
    networks:
      - app-network

networks:
  app-network:
    driver: bridge
```

### Python Client Example

See `example_integration.py` for complete implementation:

```python
from module.ai.example_integration import AIModelsClient

# Initialize client
client = AIModelsClient(
    pronunciation_url="http://localhost:8001",
    stt_url="http://localhost:8002",
    tts_url="http://localhost:8003"
)

# Check health
health = client.check_health()

# Assess pronunciation
result = client.assess_pronunciation("audio.wav", "Hello world")
print(f"Score: {result['overall_score']}")

# Transcribe audio
result = client.transcribe_audio("audio.wav", language="en")
print(f"Text: {result['text']}")

# Synthesize speech
client.synthesize_speech("Hello world", output_file="output.wav")
```

### FastAPI Integration

```python
from fastapi import FastAPI, File, UploadFile, Form
import requests
import tempfile
import os

app = FastAPI()

# Configure AI service URLs
AI_PRONUNCIATION_URL = os.getenv("AI_PRONUNCIATION_URL", "http://localhost:8001")
AI_STT_URL = os.getenv("AI_STT_URL", "http://localhost:8002")
AI_TTS_URL = os.getenv("AI_TTS_URL", "http://localhost:8003")

@app.post("/api/pronunciation/assess")
async def assess_pronunciation(
    audio: UploadFile = File(...),
    transcript: str = Form(...)
):
    # Save uploaded file
    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
        content = await audio.read()
        tmp.write(content)
        tmp_path = tmp.name
    
    # Call AI service
    with open(tmp_path, 'rb') as f:
        response = requests.post(
            f"{AI_PRONUNCIATION_URL}/assess",
            files={"audio": f},
            data={"transcript": transcript}
        )
    
    # Cleanup
    os.unlink(tmp_path)
    
    return response.json()
```

### Environment Variables

**Development**
```bash
# .env.dev
AI_PRONUNCIATION_URL=http://localhost:8001
AI_STT_URL=http://localhost:8002
AI_TTS_URL=http://localhost:8003
DEBUG=true
```

**Production**
```bash
# .env.prod
AI_PRONUNCIATION_URL=http://pronunciation:8001
AI_STT_URL=http://stt:8002
AI_TTS_URL=http://tts:8003
DEBUG=false
```

---

## 📝 API Usage Examples

### Batch Processing

Process multiple files in parallel:

```python
import concurrent.futures
import requests

def assess_file(audio_file, transcript):
    with open(audio_file, "rb") as f:
        response = requests.post(
            "http://localhost:8001/assess",
            files={"audio": f},
            data={"transcript": transcript}
        )
    return response.json()

# Process 10 files in parallel
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
    futures = [
        executor.submit(assess_file, f"audio{i}.wav", f"Text {i}")
        for i in range(10)
    ]
    
    results = [f.result() for f in futures]
```

### Connection Pooling

Use session for better performance:

```python
import requests

session = requests.Session()

# Reuse connection
for i in range(100):
    response = session.post(
        "http://localhost:8001/assess",
        files={"audio": open(f"audio{i}.wav", "rb")},
        data={"transcript": f"Text {i}"}
    )
```

### Error Handling

```python
import requests
from requests.exceptions import RequestException

try:
    response = requests.post(
        "http://localhost:8001/assess",
        files={"audio": open("audio.wav", "rb")},
        data={"transcript": "Hello world"},
        timeout=30
    )
    response.raise_for_status()
    result = response.json()
except FileNotFoundError:
    print("Audio file not found")
except RequestException as e:
    print(f"API error: {e}")
except Exception as e:
    print(f"Unexpected error: {e}")
```

### JavaScript/TypeScript Client

```javascript
// Pronunciation assessment
async function assessPronunciation(audioFile, transcript) {
    const formData = new FormData();
    formData.append('audio', audioFile);
    formData.append('transcript', transcript);
    
    const response = await fetch('http://localhost:8001/assess', {
        method: 'POST',
        body: formData
    });
    
    return await response.json();
}

// STT transcription
async function transcribeAudio(audioFile, language = 'en') {
    const formData = new FormData();
    formData.append('audio', audioFile);
    formData.append('language', language);
    
    const response = await fetch('http://localhost:8002/transcribe', {
        method: 'POST',
        body: formData
    });
    
    return await response.json();
}

// TTS synthesis
async function synthesizeSpeech(text, format = 'wav') {
    const formData = new URLSearchParams();
    formData.append('text', text);
    formData.append('format', format);
    
    const response = await fetch('http://localhost:8003/synthesize', {
        method: 'POST',
        body: formData
    });
    
    return await response.blob();
}
```

---

## 🚀 Production Deployment

### Server Requirements

**Minimum Specs:**
- CPU: 4 cores
- RAM: 8GB
- Disk: 50GB SSD
- GPU: Optional (NVIDIA with CUDA)

**Recommended Specs:**
- CPU: 8 cores
- RAM: 16GB
- Disk: 100GB SSD
- GPU: NVIDIA T4 or better

### Production Configuration

#### Create Production Docker Compose

```yaml
# docker-compose.ai.prod.yml
version: '3.8'

services:
  pronunciation:
    build:
      context: .
      dockerfile: Dockerfile.pronunciation
    container_name: ai-pronunciation-prod
    ports:
      - "8001:8001"
    env_file:
      - pronunciation/.env.production
    volumes:
      - pronunciation-cache:/app/.cache/pronunciation
    restart: unless-stopped
    deploy:
      resources:
        limits:
          cpus: '2.0'
          memory: 4G
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8001/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  stt:
    build:
      context: .
      dockerfile: Dockerfile.stt
    container_name: ai-stt-prod
    ports:
      - "8002:8002"
    env_file:
      - stt/.env.production
    volumes:
      - stt-cache:/app/.cache/stt
    restart: unless-stopped
    deploy:
      resources:
        limits:
          cpus: '2.0'
          memory: 6G

  tts:
    build:
      context: .
      dockerfile: Dockerfile.tts
    container_name: ai-tts-prod
    ports:
      - "8003:8003"
    env_file:
      - tts/.env.production
    volumes:
      - tts-cache:/app/.cache/tts
    restart: unless-stopped
    deploy:
      resources:
        limits:
          cpus: '2.0'
          memory: 4G

  nginx:
    image: nginx:alpine
    container_name: ai-nginx-prod
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/ssl:/etc/nginx/ssl:ro
    depends_on:
      - pronunciation
      - stt
      - tts
    restart: unless-stopped

volumes:
  pronunciation-cache:
  stt-cache:
  tts-cache:
```

### Nginx Configuration

```nginx
# nginx/nginx.conf
events {
    worker_connections 1024;
}

http {
    upstream pronunciation {
        server pronunciation:8001;
    }

    upstream stt {
        server stt:8002;
    }

    upstream tts {
        server tts:8003;
    }

    # Rate limiting
    limit_req_zone $binary_remote_addr zone=pronunciation_limit:10m rate=100r/m;
    limit_req_zone $binary_remote_addr zone=stt_limit:10m rate=50r/m;
    limit_req_zone $binary_remote_addr zone=tts_limit:10m rate=200r/m;

    server {
        listen 80;
        server_name ai.yourdomain.com;
        return 301 https://$server_name$request_uri;
    }

    server {
        listen 443 ssl http2;
        server_name ai.yourdomain.com;

        ssl_certificate /etc/nginx/ssl/cert.pem;
        ssl_certificate_key /etc/nginx/ssl/key.pem;

        # Security headers
        add_header X-Frame-Options "SAMEORIGIN" always;
        add_header X-Content-Type-Options "nosniff" always;

        location /pronunciation/ {
            limit_req zone=pronunciation_limit burst=10;
            proxy_pass http://pronunciation/;
            client_max_body_size 10M;
        }

        location /stt/ {
            limit_req zone=stt_limit burst=5;
            proxy_pass http://stt/;
            client_max_body_size 10M;
        }

        location /tts/ {
            limit_req zone=tts_limit burst=20;
            proxy_pass http://tts/;
        }
    }
}
```

### Scaling Services

```bash
# Scale pronunciation to 3 instances
docker-compose -f docker-compose.ai.prod.yml up -d --scale pronunciation=3

# Scale STT to 2 instances
docker-compose -f docker-compose.ai.prod.yml up -d --scale stt=2

# Scale TTS to 4 instances
docker-compose -f docker-compose.ai.prod.yml up -d --scale tts=4
```

### Monitoring & Logging

```bash
# Check resource usage
docker stats

# View logs
docker-compose -f docker-compose.ai.prod.yml logs -f

# Check specific service
docker logs -f ai-pronunciation-prod
```

---

## 🔍 Troubleshooting
```yaml
# docker-compose.dev.yml
version: '3.8'

services:
  api:
    # Your main API service
    environment:
      - AI_PRONUNCIATION_URL=http://pronunciation:8001
      - AI_STT_URL=http://stt:8002
      - AI_TTS_URL=http://tts:8003
    depends_on:
      - pronunciation
      - stt
      - tts
    networks:
      - app-network
  
  pronunciation:
    image: english-ai-pronunciation:latest
    container_name: ai-pronunciation
    networks:
      - app-network
  
  stt:
    image: english-ai-stt:latest
    container_name: ai-stt
    networks:
      - app-network
  
  tts:
    image: english-ai-tts:latest
    container_name: ai-tts
    networks:
      - app-network

networks:
  app-network:
    driver: bridge
```

### Python Client Example
```python
import requests

# Call pronunciation service
def assess_pronunciation(audio_file_path, transcript):
    with open(audio_file_path, 'rb') as f:
        files = {'audio': f}
        data = {'transcript': transcript}
        response = requests.post(
            'http://localhost:8001/assess',
            files=files,
            data=data
        )
    return response.json()

# Call STT service
def transcribe_audio(audio_file_path):
    with open(audio_file_path, 'rb') as f:
        files = {'audio': f}
        response = requests.post(
            'http://localhost:8002/transcribe',
            files=files
        )
    return response.json()

# Call TTS service
def synthesize_speech(text, output_path='output.wav'):
    data = {'text': text, 'format': 'wav'}
    response = requests.post(
        'http://localhost:8003/synthesize',
        data=data
    )
    with open(output_path, 'wb') as f:
        f.write(response.content)
    return output_path
```

## 📊 Resource Requirements

### Memory Requirements:
- **Pronunciation**: 2-4GB RAM (model ~1.2GB)
- **STT**: 1.5-3GB RAM (Whisper base ~140MB)
- **TTS**: 1.5-3GB RAM (ChatterBox model ~500MB)
- **Unified**: 4-6GB RAM (all models loaded)

### Disk Space:
- Docker images: ~3-5GB per service
- Model cache: ~2-3GB per service

## 🔧 Environment Variables

```bash
# Common
PYTHONPATH=/app
TRANSFORMERS_CACHE=/app/.cache
HF_HOME=/app/.cache

# Pronunciation specific
MODEL_ASR=facebook/wav2vec2-lv-60-espeak-cv-ft
```

## 🏥 Health Checks & Monitoring

Mỗi service có endpoint `/health` trả về:
```json
{
  "status": "healthy",
  "loaded": true
}
```

Unified service `/health` trả về:
```json
{
  "status": "healthy",
  "models": {
    "pronunciation": true,
    "stt": true,
    "tts": true
  }
}
```

## 🚀 Production Deployment

### Scaling Individual Services:
```yaml
# docker-compose.prod.yml
services:
  pronunciation:
    deploy:
      replicas: 2  # Scale up pronunciation service
      
  stt:
    deploy:
      replicas: 3  # Scale up STT service
```

### Load Balancing:
Sử dụng nginx hoặc traefik để load balance giữa các replicas.

### Environment Separation:
```bash
# Development
docker-compose -f docker-compose.ai.yml -f docker-compose.dev.yml up

# Production
docker-compose -f docker-compose.ai.yml -f docker-compose.prod.yml up
```


### Common Issues

#### 1. Container Fails to Start
```bash
# Check logs
docker-compose -f docker-compose.ai.yml logs pronunciation

# Common causes:
# - Port already in use
# - Missing .env file
# - Out of memory

# Solutions:
lsof -i :8001  # Check port
cp pronunciation/.env.example pronunciation/.env  # Create .env
docker system prune  # Free up resources
```

#### 2. Model Loading Timeout
```bash
# Increase health check timeout in docker-compose.yml
healthcheck:
  start_period: 120s  # Wait 2 minutes before first check
  interval: 60s
  timeout: 30s
```

#### 3. High Memory Usage
```bash
# Check memory usage
docker stats

# Limit memory per container
docker-compose -f docker-compose.ai.yml up -d \
  --scale pronunciation=1 \
  --memory="4g"
```

#### 4. API Not Responding
```bash
# Check if service is running
docker-compose -f docker-compose.ai.yml ps

# Check health
curl http://localhost:8001/health

# Check logs
docker logs -f ai-pronunciation
```

#### 5. Virtual Environment Issues
```bash
# Remove and recreate venvs
make clean-cache
make install-all

# Verify venvs exist
ls -la pronunciation/.venv
ls -la stt/.venv
ls -la tts/.venv
```

#### 6. UV Installation Issues
```bash
# Reinstall UV
curl -LsSf https://astral.sh/uv/install.sh | sh

# Verify installation
uv --version

# Add to PATH if needed
export PATH="$HOME/.cargo/bin:$PATH"
```

### Debug Mode

```bash
# Run container in debug mode
docker-compose -f docker-compose.ai.yml run --rm pronunciation /bin/bash

# Inside container, check environment
python -c "import torch; print(torch.__version__)"
python -c "import transformers; print(transformers.__version__)"

# Test model loading
python pronunciation_api.py
```

### Performance Optimization

**Audio Format Recommendations:**
- Best: WAV 16kHz mono PCM (fastest)
- Good: MP3 32kbps mono (smallest)
- Avoid: High bitrate stereo (slow)

**Connection Optimization:**
- Use session pooling for multiple requests
- Enable keep-alive connections
- Use parallel processing for batch operations

---

## 📊 Resource Requirements

### Memory Requirements
- **Pronunciation**: 2-4GB RAM (model ~1.2GB)
- **STT**: 1.5-3GB RAM (Whisper base ~140MB)
- **TTS**: 1.5-3GB RAM (ChatterBox ~500MB)

### Disk Space
- Docker images: ~3-5GB per service
- Model cache: ~2-3GB per service

### CPU Requirements
- Minimum: 4 cores
- Recommended: 8+ cores for production

### GPU Support (Optional)
```dockerfile
# In Dockerfile, change:
ENV DEVICE=cuda

# In docker-compose.yml, add:
services:
  pronunciation:
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
```

---

## 🎯 Quick Commands Reference

```bash
# Development
make dev-setup           # Initial setup
make install-all         # Install all dependencies
make run-pronunciation   # Run pronunciation service
make run-stt            # Run STT service
make run-tts            # Run TTS service
make health             # Check all services health

# Docker
make docker-build       # Build all containers
make docker-up          # Start all services
make docker-down        # Stop all services
make docker-logs        # View all logs
make docker-restart     # Restart all services

# Testing
./test-api-integration.sh  # Run integration tests
make test-pronunciation    # Test pronunciation
make test-stt             # Test STT
make test-tts             # Test TTS

# Cleanup
make clean-cache        # Remove venvs and caches
make docker-clean       # Remove containers and volumes
```

---

## 📚 Additional Resources

- **UV Package Manager**: https://github.com/astral-sh/uv
- **Docker Documentation**: https://docs.docker.com/
- **FastAPI Documentation**: https://fastapi.tiangolo.com/
- **Transformers (HuggingFace)**: https://huggingface.co/docs/transformers/

---

## 📞 Support

For issues or questions:
1. Check logs: `docker-compose -f docker-compose.ai.yml logs`
2. Verify health: `curl http://localhost:8001/health`
3. Review error messages in API responses
4. Check model loading status in container logs
5. Verify environment variables are set correctly

---

## 📝 Notes

- **First startup takes 2-3 minutes** to download models
- **Models are cached** after first download
- **Each service is independent** - can run/deploy separately
- **UV is 10-100x faster than pip** for dependency installation
- **Health checks recommended** before API calls
- **Rate limiting** should be implemented in production

---

**Last Updated:** 2025-11-27  
**Architecture:** Microservices with Isolated Environments  
**Status:** ✅ Production Ready


