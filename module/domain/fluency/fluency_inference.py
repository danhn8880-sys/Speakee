"""
Đây là file code ... 
"""
import numpy as np
import librosa
from loguru import logger

class FluencyVAD:
    """
    FluencyVAD là một lớp để tính toán Fluency (tự tin) của một đoạn âm thanh.
    Logic nhận vào đoạn âm thanh, trả về Fluency score
    """
    def __init__(
        self,
        frame_ms=25,
        overlap_ms=10,
        ste_threshold_db=-35,   # Ngưỡng năng lượng để tách silence
        min_silence_ms=80        # Im lặng lớn hơn 80ms mới tính là pause
    ):
        self.frame_ms = frame_ms
        self.overlap_ms = overlap_ms
        self.ste_threshold_db = ste_threshold_db
        self.min_silence_ms = min_silence_ms

    # ------------------------------
    # 1. Short-time energy (log scale)
    # ------------------------------
    def log_short_time_energy(self, frame):
        energy = np.sum(frame ** 2)
        return 10 * np.log10(energy + 1e-10)

    # ------------------------------
    # 2. Chia frame có overlap 
    # ------------------------------
    def frame_audio(self, audio: np.ndarray, sr: int) -> tuple[list, list, int, int]:
        """
        Chia audio thành các frame có overlap
        Args:
            audio: np.ndarray, âm thanh
            sr: int, sample rate
        Returns:
            frames: list, các frame
            timestamps: list, timestamp của mỗi frame
            frame_len: int, độ dài của frame
            hop_len: int, độ dài của hop
        """
        frame_len = int(sr * self.frame_ms / 1000)     # 25ms
        overlap_len = int(sr * self.overlap_ms / 1000) # 10ms
        hop_len = frame_len - overlap_len              # 15ms

        frames = []
        timestamps = []

        for start in range(0, len(audio) - frame_len, hop_len):
            frame = audio[start:start + frame_len]
            frames.append(frame)
            timestamps.append(start / sr)

        return frames, timestamps, frame_len, hop_len

    # ------------------------------
    # 3. Tính STE cho từng frame
    # ------------------------------
    def compute_frame_energies(self, frames):
        return [self.log_short_time_energy(f) for f in frames]

    # ------------------------------
    # 4. Xác định speech / silence
    # ------------------------------
    def classify_frames(self, energies):
        return [1 if e > self.ste_threshold_db else 0 for e in energies]
        # 1 = speech, 0 = silence

    # ------------------------------
    # 5. Gom các khoảng silence
    # ------------------------------
    def extract_silences(self, speech_flags, timestamps, hop_len, sr):
        silences = []
        current_start = None

        for i, flag in enumerate(speech_flags):
            if flag == 0:  # silence frame
                if current_start is None:
                    current_start = timestamps[i]
            else:  # speech frame
                if current_start is not None:
                    end = timestamps[i]
                    duration = end - current_start
                    if duration * 1000 >= self.min_silence_ms:
                        silences.append(duration)
                    current_start = None

        return silences

    # ------------------------------
    # 6. Đánh giá Fluency
    # ------------------------------
    def score_fluency(self, silences, audio_duration) -> dict:
        total_silence = sum(silences)

        pause_ratio = total_silence / audio_duration

        # Normalize điểm 0 - 100
        score = 100 - (pause_ratio * 100 * 1.8)
        score = max(0, min(100, score))/10

        return {
            "total_silence_sec": round(total_silence, 3),
            "pause_ratio": round(pause_ratio, 3),
            "num_pauses": len(silences),
            "fluency_score": round(score, 2)
        }

    # ------------------------------
    # 7. Hàm tổng hợp: input audio → output fluency
    # ------------------------------
    def compute_fluency(self, audio_path: str):
        audio, sr = librosa.load(audio_path, sr=16000)
        duration = len(audio) / sr

        frames, timestamps, frame_len, hop_len = self.frame_audio(audio, sr)
        energies = self.compute_frame_energies(frames)

        speech_flags = self.classify_frames(energies)

        silences = self.extract_silences(speech_flags, timestamps, hop_len, sr)

        return self.score_fluency(silences, duration)
        
if __name__ == "__main__":
    vad = FluencyVAD()
    result = vad.compute_fluency("/home/nguyenhuynh/Documents/english-ai/ai/audio/chatterbox_long/long_pa_1.wav")
    logger.info(result)