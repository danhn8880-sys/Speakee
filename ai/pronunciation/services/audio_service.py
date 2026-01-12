# services/audio_service.py
import os
import io
import shutil
from pydub import AudioSegment
from loguru import logger

class AudioService:
    """Service để xử lý audio files"""

    @staticmethod
    def get_session(session_id: str) -> str:
        """
        Trả về đường dẫn thư mục cho session cụ thể
        """
        # Lấy đường dẫn tương đối từ file này
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        return os.path.join(base_dir, "data", session_id)

    @staticmethod
    def save_audio_bytes(audio_bytes: bytes, session_id: str, optimize: bool = True) -> str:
        """
        Lưu audio bytes vào MỘT THƯ MỤC CON RIÊNG BIỆT.
        """
        try:
            # 1. Tạo thư mục con cho session
            session_path = AudioService.get_session(session_id)
            os.makedirs(session_path, exist_ok=True)
            
            # 2. Load audio từ bytes
            audio = AudioSegment.from_file(io.BytesIO(audio_bytes))
            
            # 3. Optimize nếu cần (convert to mono, 16kHz)
            if optimize:
                audio = audio.set_channels(1)  # Mono
                audio = audio.set_frame_rate(16000)  # 16kHz
            
            # 4. Đặt tên file là session_id.wav
            audio_file_path = os.path.join(session_path, f"{session_id}.wav")
            audio.export(audio_file_path, format="wav")
            
            logger.info(f"Audio đã được lưu: {audio_file_path}")
            return audio_file_path
            
        except Exception as e:
            logger.error(f"Lỗi khi lưu audio: {e}", exc_info=True)
            return ""
    
    @staticmethod
    def save_transcript(transcript: str, session_id: str) -> str:
        """
        Lưu transcript vào MỘT THƯ MỤC CON RIÊNG BIỆT.
        """
        try:
            # 1. Tạo thư mục con (nếu chưa có)
            session_path = AudioService.get_session(session_id)
            os.makedirs(session_path, exist_ok=True)

            # 2. Đặt tên file là session_id.lab
            lab_file_path = os.path.join(session_path, f"{session_id}.lab")
            
            with open(lab_file_path, 'w', encoding='utf-8') as f:
                f.write(transcript) # (Nên chuẩn hóa text ở đây)
            
            logger.info(f"Transcript đã được lưu: {lab_file_path}")
            return lab_file_path
            
        except Exception as e:
            logger.error(f"Lỗi khi lưu transcript: {e}", exc_info=True)
            return ""
    
    @staticmethod
    def cleanup_session_files(session_id: str):
        """Xóa toàn bộ thư mục session trong data"""
        session_path = AudioService.get_session(session_id)
        
        try:
            if os.path.exists(session_path):
                shutil.rmtree(session_path)
                logger.debug(f"Đã xóa: {session_path}")
        except Exception as e:
            logger.warning(f"Không thể xóa {session_path}: {e}")