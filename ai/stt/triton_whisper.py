from ai.stt.stt_base import STT
import torch
import numpy as np
import os
from loguru import logger
from ai.common.triton_client import TritonClient
from transformers import WhisperProcessor

class WhisperTriton(STT):
    def __init__(self, model_id="openai/whisper-small.en"):
        super().__init__()
        self.model_name = "whisper" # Default Triton model name
        
        # We still need the processor for pre-processing and decoding
        logger.info(f"Loading Whisper Processor ({model_id})...")
        self.processor = WhisperProcessor.from_pretrained(model_id)
        
        # Initialize Triton Client
        triton_url = os.getenv("TRITON_ASR_URL", "localhost:8001")
        self.triton_client = TritonClient(url=triton_url, protocol="grpc")
        
        logger.info(f"Whisper STT (Triton) initialized at {triton_url}")

    def get_text_from_audio(self, audio_data, **kwargs):
        try:
            import librosa
            import io
            
            # Load audio from bytes if needed
            if isinstance(audio_data, bytes):
                audio_np, _ = librosa.load(io.BytesIO(audio_data), sr=16000)
            else:
                audio_np = audio_data

            # Pre-processing
            input_features = self.processor(audio_np, sampling_rate=16000, return_tensors="pt").input_features
            input_numpy = input_features.squeeze(0).numpy().astype(np.float32)  # Remove batch dim [1,80,3000] -> [80,3000]

            # Triton Inference
            logger.debug(f"Sending STT inference request to Triton for model {self.model_name}")
            results = self.triton_client.infer(
                model_name=self.model_name,
                inputs_dict={"input_features": input_numpy}
            )
            
            # Post-processing
            predicted_ids = results.as_numpy("predicted_ids")
            
            # Ensure predicted_ids is 2D [batch, sequence]
            if predicted_ids.ndim == 1:
                predicted_ids = predicted_ids.reshape(1, -1)
            
            logger.debug(f"Predicted IDs shape: {predicted_ids.shape}, content: {predicted_ids}")
            
            # Skip the first 4 tokens (decoder_input_ids: <|startoftranscript|>, <|en|>, <|transcribe|>, <|notimestamps|>)
            # These were added manually in model.py for proper generation
            if predicted_ids.shape[1] > 4:
                predicted_ids = predicted_ids[:, 4:]
            
            logger.debug(f"After skipping decoder_input_ids - shape: {predicted_ids.shape}")
            transcription = self.processor.batch_decode(predicted_ids, skip_special_tokens=True)[0]
            logger.debug(f"Transcription: {transcription}")
            
            return {"text": transcription}
        
        except Exception as e:
            logger.error(f"Error in Triton STT processing: {e}", exc_info=True)
            return {"text": f"Lỗi hệ thống STT (Triton): {str(e)}"}

    def load_model(self):
        # Model is loaded on Triton, we just need the client
        pass

    def unload_model(self):
        pass
