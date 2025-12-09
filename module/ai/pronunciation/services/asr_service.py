from transformers import pipeline, Wav2Vec2Processor, Wav2Vec2ForCTC
import torch
from typing import List
import os
from loguru import logger

class PhoneticASRService:
    def __init__(self, model_id="facebook/wav2vec2-lv-60-espeak-cv-ft"):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        logger.info(f"Đang tải Phonetic ASR model ({model_id}) lên {self.device}...")
        
        # Chúng ta dùng processor và model để có thể lấy logit nếu cần,
        # nhưng pipeline thì nhanh hơn cho việc transcribe
        self.processor = Wav2Vec2Processor.from_pretrained(model_id)
        self.model = Wav2Vec2ForCTC.from_pretrained(model_id).to(self.device)
        
        # Tạo pipeline để transcribe nhanh
        self.asr_pipeline = pipeline(
            "automatic-speech-recognition",
            model=self.model,
            tokenizer=self.processor.tokenizer,
            feature_extractor=self.processor.feature_extractor,
            device=0 if self.device.type == "cuda" else -1
        )
        logger.info("Phonetic ASR model đã tải xong.")

    def transcribe_audio_to_phonemes(self, audio_file_path: str) -> List[str]:
        """
        Chạy ASR trên audio và trả về một danh sách âm vị (đã chuẩn hóa)
        """
        if not os.path.exists(audio_file_path):
            logger.error(f"Audio file not found: {audio_file_path}")
            return []
            
        try:
            # ASR pipeline xử lý việc đọc file
            result = self.asr_pipeline(audio_file_path)
            
            # 'result["text"]' sẽ là một chuỗi, ví dụ: "t ɛ l m i ə p ʌ n i..."
            raw_text = result["text"]
            
            # Chuẩn hóa:
            # Model 'jonatasgrosman' dùng '|' làm dấu cách từ
            phonemes = [p.strip() for p in raw_text.split("|") if p.strip()]
            
            # Đôi khi nó không dùng '|', mà dùng dấu cách
            if len(phonemes) <= 1 and ' ' in raw_text:
                 phonemes = raw_text.split(' ')

            logger.debug(f"ASR Hypothesis: {phonemes}")
            return phonemes
            
        except Exception as e:
            logger.error(f"Lỗi khi chạy Phonetic ASR: {e}", exc_info=True)
            return []

if __name__ == "__main__":
    asr_service = PhoneticASRService()
    test_audio_path = "/home/nguyenhuynh/Documents/english-ai/ai/pronunciation_2/audio/output.wav"
    phonemes = asr_service.transcribe_audio_to_phonemes(test_audio_path)
    print("Phonemes:", phonemes)