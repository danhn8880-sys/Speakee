from transformers import Wav2Vec2Processor
import torch
import numpy as np
from typing import List
import os
from loguru import logger
from ai.common.triton_client import TritonClient

class PhoneticASRService:
    def __init__(self, model_id="facebook/wav2vec2-lv-60-espeak-cv-ft"):
        # We still need the processor for pre-processing and decoding
        logger.info(f"Đang tải Processor ({model_id})...")
        self.processor = Wav2Vec2Processor.from_pretrained(model_id)
        
        # Initialize Triton Client
        triton_url = os.getenv("TRITON_ASR_URL", "localhost:8001")
        self.triton_client = TritonClient(url=triton_url, protocol="grpc")
        self.model_name = "asr_wav2vec2"
        
        logger.info(f"Phonetic ASR Service initialized with Triton at {triton_url}")

    def transcribe_audio_to_phonemes(self, audio_file_path: str) -> List[str]:
        """
        Chạy ASR thông qua Triton và trả về một danh sách âm vị
        """
        if not os.path.exists(audio_file_path):
            logger.error(f"Audio file not found: {audio_file_path}")
            return []
            
        try:
            import librosa
            # Load audio
            speech, sample_rate = librosa.load(audio_file_path, sr=16000)
            
            # Pre-processing
            input_values = self.processor(speech, return_tensors="pt", sampling_rate=16000).input_values
            input_numpy = input_values.numpy().astype(np.float32)

            # Triton Inference
            logger.debug(f"Sending inference request to Triton for model {self.model_name}")
            results = self.triton_client.infer(
                model_name=self.model_name,
                inputs_dict={"input_values": input_numpy}
            )
            
            # Post-processing (Greedy Decoding)
            logits = results.as_numpy("logits")
            predicted_ids = np.argmax(logits, axis=-1)
            
            # Decode using processor
            transcription = self.processor.batch_decode(torch.from_numpy(predicted_ids))[0]
            
            # Model 'jonatasgrosman' dùng '|' làm dấu cách từ, 
            # nhưng model 'facebook/wav2vec2-lv-60-espeak-cv-ft' dùng space
            phonemes = [p.strip() for p in transcription.split(" ") if p.strip()]

            logger.debug(f"ASR Hypothesis (Triton): {phonemes}")
            return phonemes
            
        except Exception as e:
            logger.error(f"Lỗi khi chạy Phonetic ASR qua Triton: {e}", exc_info=True)
            return []

if __name__ == "__main__":
    asr_service = PhoneticASRService()
    test_audio_path = "/home/nguyenhuynh/Documents/english-ai/ai/ai/pronunciation/audio/user_test.wav"
    if os.path.exists(test_audio_path):
        phonemes = asr_service.transcribe_audio_to_phonemes(test_audio_path)
        print("Phonemes:", phonemes)
    else:
        print(f"Test audio not found at {test_audio_path}")