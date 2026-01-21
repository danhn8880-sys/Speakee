
import torch
import torchaudio


import time

from chatterbox import ChatterboxTTS
from loguru import logger
class ChatterboxInference():
    def __init__(self):
        start_time = time.time()
        device = "cuda"
        self.model = ChatterboxTTS.from_pretrained(device=device)
        torch.cuda.synchronize() 
        end_time = time.time()
        logger.info(f"Model loaded in {end_time - start_time:.2f} seconds")
        logger.info(f"Model is using {torch.cuda.memory_allocated() / 1024 / 1024:.2f} MB of VRAM")
        
    def generate(self, text: str):
        with torch.no_grad():
            start_time = time.time()
            wav = self.model.generate(
                text,
                audio_prompt_path=None,   # clone từ voice mẫu (tùy chọn)
                exaggeration=0.5,         # mức độ biểu cảm (emotion intensity)
                cfg_weight=0.2https://openproject.dutai.site/projects/speakee/work_packages/111/activity,           # mức độ giữ giọng reference (guidance strength)
            )
            end_time = time.time()
            logger.info(f"Generation completed in {end_time - start_time:.2f} seconds")
            # self.save(wav, "to.wav")
            return wav

    def save(self, wav: torch.Tensor, path: str):
        torchaudio.save(path, wav.cpu(), self.model.sr, format="wav")
    
if __name__ == "__main__":
    model = ChatterboxInference()
    wav = model.generate("Hello, how are you?")
    model.save(wav, "test.wav")