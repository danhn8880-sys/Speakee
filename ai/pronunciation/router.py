from fastapi import APIRouter, File, UploadFile, Form, HTTPException, Request, Depends
import logging
import json
from ai.pronunciation.core.pronunciation import Pronunciation

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/pronunciation", tags=["pronunciation"])

def get_pronunciation_model(request: Request):
    if not hasattr(request.app.state, 'pronunciation_model'):
        raise HTTPException(status_code=503, detail="Pronunciation model not initialized")
    return request.app.state.pronunciation_model

@router.get("/health")
async def health(request: Request):
    try:
        model = get_pronunciation_model(request)
        return {"status": "healthy", "loaded": True, "model_type": "pronunciation_assessment"}
    except HTTPException as e:
        return {"status": "unhealthy", "loaded": False, "error": e.detail}

@router.post("/assess")
async def assess(
    audio: UploadFile = File(..., description="Audio file (wav/mp3/m4a)"),
    transcript: str = Form(..., description="User's transcript"),
    language: str = Form("en", description="Language code"),
    model = Depends(get_pronunciation_model)
):
    try:
        audio_bytes = await audio.read()
        error_description_json = await model.process_pronunciation_assessment_auto(
            audio_bytes=audio_bytes,
            transcript=transcript,
            language=language
        )
        result = json.loads(error_description_json)
        return {
            "success": True,
            "status": result.get("status", "error"),
            "message": result.get("message", ""),
            "errors": result.get("errors", {}),
            "overall_score": result.get("overall_score", 0.0),
            "audio_urls": result.get("audio_urls", {})
        }
    except Exception as e:
        logger.error(f"Assessment error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Assessment failed: {str(e)}")
