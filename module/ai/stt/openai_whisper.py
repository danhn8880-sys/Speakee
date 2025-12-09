import torch
from transformers import pipeline
from stt_base import STT
import time
from loguru import logger

class WhisperBase(STT):
    def __init__(self):
        super().__init__()
        self.transcriber = None
        try:
            device = torch.device("cuda")
            self.transcriber = pipeline(
                "automatic-speech-recognition",
                model="openai/whisper-small.en",  
                device=device,
                chunk_length_s=30,
            )
            logger.info("Loaded Whisper STT model on GPU successfully")
        except Exception as e:
            logger.error(f"Failed to load Whisper STT model on GPU: {e}")

    def get_text_from_audio(self, audio_data, **kwargs):
        try:
            # Xác định đầu vào: mảng numpy hoặc filepath
            model_input = None
            if audio_data is not None:
                model_input = audio_data
                logger.info("Processing STT from NumPy array (Streamlit)...")
            elif "saved_file_path" in kwargs:
                model_input = kwargs.get("saved_file_path")
                logger.info(f"Processing STT from file: {model_input}")
            else:
                logger.info("No audio data or file path provided.")
                return {"text": "Lỗi: Không có dữ liệu âm thanh đầu vào."}

            output = self.transcriber(model_input)
            return output
        
        except Exception as e:
            logger.error(f"Error in audio processing: {e}", exc_info=True)
            return {"text": "Lỗi hệ thống chuyển đổi âm thanh thành văn bản."}
                 
    def __del__(self):
        self.transcriber = None

if __name__ == "__main__":
    # Test nhanh WhisperBase
    stt = WhisperBase()
    result = stt.get_text_from_audio(None, saved_file_path="/home/nguyenhuynh/Documents/english-ai/ai/pronunciation/data/mfa_corpus/output.wav")
    print("Transcription Result:", result)