from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import StreamingResponse
import tempfile
import os
import logging
import librosa
import numpy as np
import scipy.io.wavfile as wavfile
from ai.common.triton_client import TritonClient

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/tts", tags=["tts"])

@router.get("/health")
async def health(request: Request):
    return {"status": "healthy", "mode": "triton_client", "model_type": "text_to_speech"}

@router.post("/synthesize")
async def synthesize(
    text: str = Form(..., description="Text to convert to speech"),
    format: str = Form("wav", description="Output format (wav/mp3)")
):
    try:
        triton_url = os.getenv("TRITON_TTS_URL", "localhost:8001")
        client = TritonClient(url=triton_url, protocol="grpc")
        
        text_input = np.array([text.encode('utf-8')], dtype=np.object_)
        results = client.infer(model_name="tts_chatterbox", inputs_dict={"TEXT": text_input})
        audio_numpy = results.as_numpy("AUDIO").squeeze(0)
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=f".{format}") as tmp_file:
            tmp_path = tmp_file.name
        
        audio_int16 = (audio_numpy * 32767).astype(np.int16)
        wavfile.write(tmp_path, 22050, audio_int16)
        
        def iterfile():
            with open(tmp_path, mode="rb") as file:
                yield from file
            os.remove(tmp_path)
            
        return StreamingResponse(iterfile(), media_type="audio/wav" if format == "wav" else "audio/mpeg")
    except Exception as e:
        logger.error(f"Synthesis error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Synthesis failed: {str(e)}")

@router.post("/synthesize-word")
async def synthesize_word(
    word: str = Form(..., description="Single word"),
    speed: float = Form(0.9, description="Speed")
):
    try:
        full_text = f"The word is, {word}!"
        triton_url = os.getenv("TRITON_TTS_URL", "localhost:8001")
        client = TritonClient(url=triton_url, protocol="grpc")
        
        text_input = np.array([full_text.encode('utf-8')], dtype=np.object_)
        results = client.infer(model_name="tts_chatterbox", inputs_dict={"TEXT": text_input})
        audio_numpy = results.as_numpy("AUDIO").squeeze(0)
        
        intervals = librosa.effects.split(audio_numpy, top_db=30)
        audio_final = audio_numpy[intervals[-1][0]:intervals[-1][1]] if len(intervals) > 0 else audio_numpy
        
        audio_int16 = (audio_final * 32767).astype(np.int16)
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp_file:
            tmp_path = tmp_file.name
            
        wavfile.write(tmp_path, 24000, audio_int16)
        
        def iterfile():
            with open(tmp_path, mode="rb") as file:
                yield from file
            os.remove(tmp_path)
            
        return StreamingResponse(iterfile(), media_type="audio/wav")
    except Exception as e:
        logger.error(f"Word synthesis error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Word synthesis failed: {str(e)}")
