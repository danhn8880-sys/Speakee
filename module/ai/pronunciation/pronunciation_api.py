"""
Pronunciation Assessment Microservice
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
    - Startup: Load model into app.state
    - Shutdown: Unload model
    """
    logger.info("🚀 Starting Pronunciation API...")
    
    try:
        from core.pronunciation import Pronunciation
        
        # Load model vào app.state (không dùng global)
        app.state.pronunciation_model = Pronunciation()
        app.state.pronunciation_model.load_model()
        
        logger.info("✓ Pronunciation model loaded successfully")
        
    except Exception as e:
        logger.error(f"✗ Failed to load model: {e}", exc_info=True)
        raise
    
    yield  # App is running
    
    # Cleanup on shutdown
    logger.info("🛑 Shutting down Pronunciation API...")
    if hasattr(app.state, 'pronunciation_model'):
        try:
            app.state.pronunciation_model.unload_model()
            logger.info("✓ Model unloaded")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")


app = FastAPI(
    title="Pronunciation Assessment API",
    description="Microservice for pronunciation assessment",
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


def get_pronunciation_model(request: Request):
    """
    Dependency function to get model from app.state
    Raises HTTPException if model not ready
    """
    if not hasattr(request.app.state, 'pronunciation_model'):
        raise HTTPException(
            status_code=503,
            detail="Model not initialized"
        )
    
    model = request.app.state.pronunciation_model
    
    if not hasattr(model, 'loaded') or not model.loaded:
        raise HTTPException(
            status_code=503,
            detail="Model not ready"
        )
    
    return model


@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "service": "Pronunciation Assessment API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "health": "GET /health",
            "assess": "POST /assess"
        }
    }


@app.get("/health")
async def health(request: Request):
    """
    Health check endpoint
    Returns model status and readiness
    """
    try:
        model = get_pronunciation_model(request)
        return {
            "status": "healthy",
            "loaded": True,
            "model_type": "pronunciation_assessment"
        }
    except HTTPException as e:
        return {
            "status": "unhealthy",
            "loaded": False,
            "error": e.detail
        }

@app.post("/assess")
async def assess_auto(
    audio: UploadFile = File(..., description="Audio file (wav/mp3/m4a)"),
    transcript: str = Form(..., description="User's transcript (raw, not corrected)"),
    language: str = Form("en", description="Language code (en, vi, etc.)"),
    model = Depends(get_pronunciation_model)
):
    """
    Assess pronunciation quality with provided transcript
    
    Flow:
    1. Save audio -> file
    2. transcript -> Grammar LLM -> corrected_text
    3. Use corrected_text to assess pronunciation
    4. Upload corrected audio to MinIO and return URLs
    
    Args:
        audio: Audio file containing speech
        transcript: Raw transcript from user (will be grammar-corrected)
        language: Language code (default: en)
        
    Returns:
        {
            "success": bool,
            "status": str,              # "perfect" | "error"
            "message": str,             # Feedback message
            "errors": dict,             # {"WORD": "error description"}
            "overall_score": float,     # 0-100
            "audio_urls": dict          # {"WORD": "presigned_url"}
        }
    """
    try:
        # Read audio file
        audio_bytes = await audio.read()
        
        # Process with transcript
        error_description_json = await model.process_pronunciation_assessment_auto(
            audio_bytes=audio_bytes,
            transcript=transcript,
            language=language
        )
        
        # Parse JSON response
        import json
        result = json.loads(error_description_json)
        
        # Extract data from result
        score = result.get("overall_score", 0.0)
        status = result.get("status", "error")
        message = result.get("message", "")
        errors = result.get("errors", {})
        audio_urls = result.get("audio_urls", {})
        
        logger.info(f"Assessment (auto) completed: score={score}, status={status}, audio_urls={len(audio_urls)}")
        
        return {
            "success": True,
            "status": status,
            "message": message,
            "errors": errors,
            "overall_score": score,
            "audio_urls": audio_urls
        }
        
    except Exception as e:
        logger.error(f"Assessment (auto) error: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Assessment failed: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "pronunciation_api:app",
        host="0.0.0.0",
        port=8001,
        reload=False
    )