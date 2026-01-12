from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging
import os
from ai.pronunciation.router import router as pronunciation_router
from ai.stt.router import router as stt_router
from ai.tts.router import router as tts_router

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("ai-service")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Unified lifespan manager for all AI services"""
    logger.info("🚀 Starting Unified AI Service...")
    
    # 1. Initialize STT 
    try:
        from ai.stt.triton_whisper import WhisperTriton
        app.state.stt_model = WhisperTriton()
        logger.info("✓ STT model initialized (Triton)")
    except Exception as e:
        logger.error(f"✗ Failed to initialize STT: {e}")

    # 2. Initialize Pronunciation
    try:
        from ai.pronunciation.core.pronunciation import Pronunciation
        app.state.pronunciation_model = Pronunciation()
        app.state.pronunciation_model.load_model()
        logger.info("✓ Pronunciation model initialized")
    except Exception as e:
        logger.error(f"✗ Failed to initialize Pronunciation: {e}")
        
    yield
    
    logger.info("🛑 Shutting down AI Service...")
    # Cleanup
    if hasattr(app.state, 'pronunciation_model'):
        app.state.pronunciation_model.unload_model()

app = FastAPI(
    title="Unified AI Orchestration API",
    description="Consolidated API for ASR, TTS, and Pronunciation Assessment",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(pronunciation_router)
app.include_router(stt_router)
app.include_router(tts_router)

@app.get("/")
async def root():
    return {
        "service": "Unified AI Orchestration Service",
        "status": "online",
        "triton_status": "connected"
    }
