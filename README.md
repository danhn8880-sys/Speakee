<div align="center">

# 🎙️ Speakee

**AI-Powered English Speaking Practice Platform**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.121+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)](https://reactjs.org)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.x-3178C6?logo=typescript&logoColor=white)](https://typescriptlang.org)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://docker.com)
[![NVIDIA Triton](https://img.shields.io/badge/Triton-Inference%20Server-76B900?logo=nvidia&logoColor=white)](https://developer.nvidia.com/triton-inference-server)

*Luyện nói tiếng Anh thông minh với phản hồi tức thì từ AI — phân tích phát âm, sửa ngữ pháp, hội thoại theo tình huống*

</div>

---

## ✨ Tính năng chính

| Tính năng | Mô tả |
|-----------|-------|
| 🎤 **Phân tích phát âm** | ASR real-time với Wav2Vec2 & Whisper, đánh giá độ chính xác từng âm tiết |
| 🤖 **Hội thoại AI** | Roleplay theo tình huống, multi-agent pipeline (Gemini + BK-LLM) |
| 📝 **Sửa ngữ pháp** | Grammar checker tích hợp, gợi ý câu tự nhiên hơn |
| 🔊 **Text-to-Speech** | Tổng hợp giọng nói với Chatterbox TTS |
| 📊 **Theo dõi tiến độ** | Lịch sử hội thoại, thống kê luyện tập |
| 🔔 **Web Push Notifications** | Nhắc nhở luyện tập qua VAPID |
| 📱 **PWA** | Cài đặt như ứng dụng native trên mobile/desktop |

---

## 🏗️ Kiến trúc hệ thống

```mermaid
graph TB
    subgraph Client["📱 Client Layer"]
        FE["React 18 + TypeScript<br/>(Vite PWA)"]
    end

    subgraph API["⚡ API Layer"]
        FAST["FastAPI<br/>(uvicorn)"]
        AUTH["Auth Middleware<br/>(JWT + Google OAuth)"]
        MW["Logging Middleware"]
    end

    subgraph Workers["⚙️ Background Workers"]
        CEL["Celery Worker<br/>(concurrency=4)"]
        REDIS["Redis<br/>(Stream + Queue)"]
    end

    subgraph AI["🤖 AI Layer"]
        TRITON["NVIDIA Triton<br/>Inference Server"]
        WAV["Wav2Vec2<br/>(ASR)"]
        WHIS["Whisper<br/>(Speech-to-Text)"]
        TTS["Chatterbox TTS<br/>(Text-to-Speech)"]
        AGENT["Multi-Agent Pipeline<br/>(LangChain)"]
        GEMINI["Gemini LLM"]
        BKLLM["BK-LLM"]
    end

    subgraph Storage["🗄️ Data Layer"]
        PG["PostgreSQL 16<br/>(Alembic migrations)"]
        MINIO["MinIO<br/>(Audio + Images)"]
    end

    FE -->|"REST / WebSocket"| FAST
    FAST --- AUTH
    FAST --- MW
    FAST -->|"Enqueue tasks"| REDIS
    REDIS --> CEL
    FAST -->|"gRPC"| TRITON
    CEL -->|"gRPC"| TRITON
    TRITON --> WAV
    TRITON --> WHIS
    TRITON --> TTS
    FAST --> AGENT
    AGENT --> GEMINI
    AGENT --> BKLLM
    FAST <--> PG
    CEL <--> PG
    FAST <--> MINIO
    CEL <--> MINIO
```

---

## 🔄 Luồng xử lý hội thoại

```mermaid
sequenceDiagram
    actor User as 👤 User
    participant FE as React PWA
    participant API as FastAPI
    participant Redis as Redis Queue
    participant Worker as Celery Worker
    participant Triton as Triton Server
    participant LLM as AI Agent (LangChain)
    participant DB as PostgreSQL

    User->>FE: Ghi âm / nhập text
    FE->>API: POST /api/v1/conversation/message
    API->>API: Xác thực JWT
    API->>Redis: Enqueue message task
    API-->>FE: 202 Accepted (task_id)

    Redis->>Worker: Dequeue task
    Worker->>Triton: gRPC - ASR (Wav2Vec2/Whisper)
    Triton-->>Worker: Transcript + confidence
    Worker->>LLM: Phân tích + sinh phản hồi
    Note over LLM: Grammar Agent<br/>Roleplay Agent<br/>Suggestion Agent<br/>Task Completion Agent
    LLM-->>Worker: AI response + feedback
    Worker->>Triton: gRPC - TTS (Chatterbox)
    Triton-->>Worker: Audio stream
    Worker->>DB: Lưu lịch sử hội thoại
    Worker-->>FE: WebSocket push kết quả
    FE-->>User: Hiển thị phản hồi + phát audio
```

---

## 🛠️ Tech Stack

### Backend
- **Runtime**: Python 3.12 · [`uv`](https://github.com/astral-sh/uv) package manager
- **Framework**: FastAPI · Uvicorn · Gunicorn
- **Database**: PostgreSQL 16 · SQLAlchemy · Alembic (migrations)
- **Cache / Queue**: Redis 7 · Celery 5
- **Object Storage**: MinIO
- **AI / ML**: LangChain · Gemini API · Transformers · Tritonclient (gRPC/HTTP)
- **Audio**: librosa · soundfile · jiwer (WER) · eng-to-ipa

### AI Models (NVIDIA Triton)
| Model | Dùng cho |
|-------|---------|
| `asr_wav2vec2` | Nhận dạng tiếng nói, đánh giá phát âm |
| `whisper` | Speech-to-Text chất lượng cao |
| `tts_chatterbox` | Tổng hợp giọng nói tự nhiên |

### Frontend
- **Framework**: React 18 · TypeScript · Vite
- **Styling**: Tailwind CSS · Framer Motion · GSAP
- **State**: Zustand · TanStack Query
- **PWA**: vite-plugin-pwa · Web Push (VAPID)
- **i18n**: i18next

### Infrastructure
- **Containerization**: Docker Compose · NVIDIA GPU runtime
- **Proxy**: Nginx (frontend)
- **CI/CD**: GitHub Actions (`.github/`)
- **Auth**: JWT · Google OAuth 2.0

---

## 🚀 Khởi động nhanh

### Yêu cầu hệ thống
- Docker & Docker Compose
- NVIDIA GPU + NVIDIA Container Toolkit *(cho Triton)*
- Python 3.12 + `uv` *(phát triển local)*
- Node.js 20+ *(phát triển frontend)*

### 1. Cấu hình môi trường

```bash
cp .env.example .env
# Chỉnh sửa .env với thông tin của bạn
```

> Các biến bắt buộc: `POSTGRES_*`, `SECRET_KEY`, `API_KEYS_GEMINI`, `MINIO_*`, `GOOGLE_CLIENT_*`

### 2. Chạy với Docker (Khuyến nghị)

```bash
# Production
make up-prod

# Development (hot-reload)
make up-dev

# Chỉ infrastructure (DB, Redis, MinIO, Triton)
make up-shared
```

### 3. Phát triển local

```bash
# Backend
uv sync
make database          # Khởi động PostgreSQL
make migration-upgrade # Áp dụng migrations
make api               # Chạy API (port 3002)
make worker            # Chạy Celery worker

# Frontend
cd frontend && npm install
npm run dev            # Chạy dev server (port 5173)
```

---

## 📋 Các lệnh Makefile

```bash
# Phát triển
make api               # Chạy API server
make frontend          # Chạy frontend
make worker            # Chạy Celery worker

# Database Migration
make migration-revision MSG="add_user_table"  # Tạo migration
make migration-upgrade                         # Áp dụng migrations
make migration-history                         # Xem lịch sử

# Docker
make up-prod           # Khởi động production
make up-dev            # Khởi động development
make down-all          # Dừng tất cả services
make logs-prod         # Xem logs production

# Code Quality
make check             # Mypy + Ruff
make lint              # Mypy type checking
make ruff              # Ruff linter + auto-fix
```

---

## 📁 Cấu trúc dự án

```
speakee/
├── api/                    # FastAPI application
│   ├── controller/         # Route handlers
│   ├── middleware/         # Auth, logging middleware
│   ├── service/            # Business logic
│   └── main.py             # App entrypoint
├── module/                 # Shared modules
│   ├── database/           # PostgreSQL, Redis, MinIO clients
│   ├── domain/             # Core domain logic
│   │   ├── agent/          # LangChain AI agents
│   │   ├── feedback/       # Pronunciation feedback
│   │   ├── triton/         # Triton inference wrappers
│   │   └── historymanager/ # Conversation history
│   └── worker/             # Celery tasks
├── ai/                     # AI inference service
│   └── model_repository/   # Triton model configs
│       ├── asr_wav2vec2/
│       ├── whisper/
│       └── tts_chatterbox/
├── frontend/               # React PWA
│   └── src/
├── docker/                 # Dockerfiles
├── scripts/                # Utility scripts
├── settings.py             # Pydantic settings
├── docker-compose.yml      # Container orchestration
└── Makefile                # Dev automation
```

---

## 🔧 Health Check

API cung cấp endpoint kiểm tra trạng thái toàn bộ hệ thống:

```bash
curl http://localhost:5055/health
```

Kiểm tra: **PostgreSQL** · **Redis** · **MinIO** · **Triton Server** · **Celery Worker** · **Gemini LLM** · **BK-LLM**

---

## 📄 License

© 2025 Speakee. All rights reserved.
