from fastapi import APIRouter, File, UploadFile, HTTPException, Request, Depends
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/stt", tags=["stt"])

def get_stt_model(request: Request):
    if not hasattr(request.app.state, 'stt_model'):
        raise HTTPException(status_code=503, detail="STT model not initialized")
    return request.app.state.stt_model

@router.get("/health")
async def health(request: Request):
    try:
        model = get_stt_model(request)
        return {"status": "healthy", "loaded": True, "model_type": "speech_to_text"}
    except HTTPException as e:
        return {"status": "unhealthy", "loaded": False, "error": e.detail}

@router.post("/transcribe")
async def transcribe(
    audio: UploadFile = File(..., description="Audio file to transcribe"),
    model = Depends(get_stt_model)
):
    try:
        audio_bytes = await audio.read()
        result = model.get_text_from_audio(audio_data=audio_bytes)
        
        if isinstance(result, dict):
            text = result.get('text', '')
        else:
            text = str(result)
            
        return {"success": True, "text": text}
    except Exception as e:
        logger.error(f"Transcription error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")
