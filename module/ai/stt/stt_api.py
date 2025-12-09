"""
Speech-to-Text Microservice
"""
from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from typing import Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager
    - Startup: Load STT model into app.state
    - Shutdown: Unload model
    """
    logger.info("🚀 Starting STT API...")
    
    try:
        from openai_whisper import WhisperBase
        
        # Load model vào app.state
        app.state.stt_model = WhisperBase()
        
        logger.info("✓ STT model loaded successfully")
        
    except Exception as e:
        logger.error(f"✗ Failed to load model: {e}", exc_info=True)
        raise
    
    yield  # App is running
    
    # Cleanup on shutdown
    logger.info("🛑 Shutting down STT API...")
    if hasattr(app.state, 'stt_model'):
        try:
            del app.state.stt_model
            logger.info('Clean model successfully!')
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")


app = FastAPI(
    title="Speech-to-Text API",
    description="Microservice for speech-to-text transcription",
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


def get_stt_model(request: Request):
    """
    Dependency function to get STT model from app.state
    """
    if not hasattr(request.app.state, 'stt_model'):
        raise HTTPException(
            status_code=503,
            detail="STT model not initialized"
        )
    return request.app.state.stt_model


@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "service": "Speech-to-Text API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "health": "GET /health",
            "transcribe": "POST /transcribe"
        }
    }


@app.get("/health")
async def health(request: Request):
    """
    Health check endpoint
    Returns model status and readiness
    """
    try:
        model = get_stt_model(request)
        return {
            "status": "healthy",
            "loaded": True,
            "model_type": "speech_to_text"
        }
    except HTTPException as e:
        return {
            "status": "unhealthy",
            "loaded": False,
            "error": e.detail
        }


@app.post("/transcribe")
async def transcribe(
    audio: UploadFile = File(..., description="Audio file to transcribe"),
    model = Depends(get_stt_model)
):
    """
    Transcribe speech to text
    
    Args:
        audio: Audio file (wav/mp3/m4a/etc.)
        
    Returns:
        {
            "success": bool,
            "text": str,      # Transcribed text
        }
    """
    try:
        # Read audio file
        audio_bytes = await audio.read()
        
        # Transcribe audio
        result = model.get_text_from_audio(
            audio_data=audio_bytes,
        )
        
        # Extract text from result (Whisper returns dict)
        if isinstance(result, dict):
            text = result.get('text', '')
        else:
            text = str(result)
        
        logger.info(f"Transcription completed: {len(text)} characters")
        
        return {
            "success": True,
            "text": text,
        }
        
    except Exception as e:
        logger.error(f"Transcription error: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Transcription failed: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "stt_api:app",
        host="0.0.0.0",
        port=8002,
        reload=False
    )