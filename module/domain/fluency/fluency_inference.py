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
    # 4. Xác định speech / silence (detect real pauses)
    # ------------------------------
    def classify_frames(self, energies):
        """
        Phát hiện pauses thực sự bằng cách so sánh với mức speech trung bình.
        Silence = frames có energy thấp hơn đáng kể so với mức speech.
        
        Logic:
        1. Tính mức speech trung bình (dùng median để loại outliers)
        2. Threshold = speech_level - 15dB (silence phải thấp hơn speech ít nhất 15dB)
        3. Đảm bảo threshold không quá thấp (min = -40dB)
        """
        if not energies:
            return []
        
        energies_array = np.array(energies)
        
        # Tính mức speech trung bình (dùng percentile 75 để lấy mức speech thực)
        # Vì speech thường có energy cao hơn silence
        speech_level = np.percentile(energies_array, 75)
        
        # Threshold = speech_level - 15dB
        # Một pause thực sự phải có energy thấp hơn speech ít nhất 15dB
        dynamic_threshold = speech_level - 15
        
        # Đảm bảo threshold không quá thấp (để tránh bỏ sót pauses ở môi trường yên tĩnh)
        min_threshold = -40  # Absolute minimum
        final_threshold = max(dynamic_threshold, min_threshold)
        
        # Cũng đảm bảo không vượt quá mức cho phép
        final_threshold = max(final_threshold, self.ste_threshold_db)
        
        logger.debug("   Pause detection threshold calculation:")
        logger.debug(f"   - Speech level (P75): {speech_level:.2f}dB")
        logger.debug(f"   - Dynamic threshold (speech - 15dB): {dynamic_threshold:.2f}dB")
        logger.debug(f"   - Final threshold: {final_threshold:.2f}dB")
        
        return [1 if e > final_threshold else 0 for e in energies]
        # 1 = speech, 0 = silence (potential pause)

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
        # Công thức: score = 100 - (pause_ratio * 100 * 1.8)
        # Ví dụ: pause_ratio = 0.3 (30% im lặng) => score = 100 - 54 = 46
        raw_score = 100 - (pause_ratio * 100 * 1.8)
        score = max(0, min(100, raw_score))
        
        # Log chi tiết để debug
        logger.debug(f"📊 Fluency Score Calculation:")
        logger.debug(f"   - Audio duration: {audio_duration:.2f}s")
        logger.debug(f"   - Total silence: {total_silence:.2f}s")
        logger.debug(f"   - Number of pauses: {len(silences)}")
        logger.debug(f"   - Pause ratio: {pause_ratio:.2%}")
        logger.debug(f"   - Raw score (before clamping): {raw_score:.2f}")
        logger.debug(f"   - Final fluency score: {score:.2f}/100")
        
        if silences:
            logger.debug(f"   - Pause durations: {[round(s, 3) for s in silences]}")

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
        logger.info(f"⏱️ Computing fluency for audio: {audio_path}")
        
        audio, sr = librosa.load(audio_path, sr=16000)
        duration = len(audio) / sr
        logger.debug(f"   Loaded audio: {len(audio)} samples, {sr}Hz, duration={duration:.2f}s")

        frames, timestamps, frame_len, hop_len = self.frame_audio(audio, sr)
        logger.debug(f"   Framing: {len(frames)} frames, frame_len={frame_len}, hop_len={hop_len}")
        
        energies = self.compute_frame_energies(frames)
        
        # Log energy statistics for debugging
        if energies:
            min_energy = min(energies)
            max_energy = max(energies)
            avg_energy = sum(energies) / len(energies)
            logger.debug(f"   Energy stats: min={min_energy:.2f}dB, max={max_energy:.2f}dB, avg={avg_energy:.2f}dB")
            logger.debug(f"   STE threshold: {self.ste_threshold_db}dB (frames below this are silence)")

        speech_flags = self.classify_frames(energies)
        num_speech = sum(speech_flags)
        num_silence = len(speech_flags) - num_speech
        logger.debug(f"   Classification: {num_speech} speech frames, {num_silence} silence frames")

        silences = self.extract_silences(speech_flags, timestamps, hop_len, sr)
        logger.debug(f"   Detected {len(silences)} significant pauses (>={self.min_silence_ms}ms)")

        result = self.score_fluency(silences, duration)
        
        # Log kết quả cuối cùng với cảnh báo nếu điểm thấp
        if result['fluency_score'] < 50:
            logger.warning(f"⚠️ LOW FLUENCY SCORE: {result['fluency_score']}/100")
            logger.warning(f"   Possible issues:")
            if result['pause_ratio'] > 0.3:
                logger.warning(f"   - High pause ratio: {result['pause_ratio']:.2%} (>30% of audio is silence)")
            if result['num_pauses'] > 10:
                logger.warning(f"   - Too many pauses: {result['num_pauses']} pauses detected")
            if result['total_silence_sec'] > 3:
                logger.warning(f"   - Long total silence: {result['total_silence_sec']:.2f}s")
        
        return result
        
if __name__ == "__main__":
    vad = FluencyVAD()
    result = vad.compute_fluency("/home/nguyenhuynh/Documents/english-ai/ai/audio/chatterbox_long/long_pa_1.wav")
    logger.info(result)