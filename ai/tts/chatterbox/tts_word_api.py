# chạy trên cpu
import uvicorn
import numpy as np
import librosa
import torch
import scipy.io.wavfile as wavfile
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel
from g2p_en import G2p
import os


# Import class ChatterboxTTS từ src của bạn
from chatterbox import ChatterboxTTS

app = FastAPI(title="Speakee Single Word TTS API")
g2p = G2p()

# Khởi tạo model từ pretrained (download từ Hugging Face)
device = "cuda" if torch.cuda.is_available() else "cpu"
# device = "cpu"
model = ChatterboxTTS.from_pretrained(device) 

class WordRequest(BaseModel):
    word: str
    speed: float = 0.9 # Mặc định đọc chậm hơn một chút cho rõ

# def word_to_phonemes(word):
#     phonemes = g2p(word)
#     # 1. Xóa bỏ các con số (trọng âm) như 1, 0, 2
#     # 2. Chuyển về chữ thường để tránh model hiểu là tên viết tắt
#     clean_phonemes = ["".join([c for c in p if c.isalpha()]).lower() for p in phonemes]
    
#     # 3. Nối lại KHÔNG dùng khoảng trắng, hoặc dùng dấu gạch ngang
#     # Thử nối liền trước: "byootiful"
#     result = "".join(clean_phonemes)
    
#     # Thêm dấu chấm cảm để model đọc dứt khoát hơn
#     return f"{result}!"

def get_clean_text(word):
    # Dùng chính từ đó nhưng thêm dấu chấm cảm để model đọc dứt khoát
    # Thêm khoảng lặng ảo bằng dấu phẩy
    return f"The word is, {word}!"

@app.post("/synthesize-word")
async def synthesize_word(data: WordRequest):
    try:
        final_text = get_clean_text(data.word)
        
        # 1. Sinh âm thanh
        audio_data = model.generate(text=final_text, temperature=0.3)
        audio_numpy = audio_data.detach().numpy().squeeze()
        
        # 2. Tách các đoạn có âm thanh (Non-silent intervals)
        # top_db=30: độ nhạy để nhận diện tiếng nói
        intervals = librosa.effects.split(audio_numpy, top_db=30)
        
        if len(intervals) > 0:
            # Lấy đoạn âm thanh cuối cùng (chính là từ bạn cần test)
            start, end = intervals[-1]
            audio_final = audio_numpy[start:end]
        else:
            audio_final = audio_numpy

        # 3. Chuẩn hóa và lưu file
        audio_int16 = (audio_final * 32767).astype(np.int16)
        output_path = "word_output.wav"
        wavfile.write(output_path, 24000, audio_int16)
        
        return FileResponse(output_path, media_type="audio/wav")
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    # Chạy ở port 8004 để không trùng với API chính (8003)
    uvicorn.run(app, host="0.0.0.0", port=8004)