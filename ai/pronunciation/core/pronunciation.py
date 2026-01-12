import os
import uuid
import json
from ai.pronunciation.core.base_audio import BaseAudioAssessor
from ai.pronunciation.core.phoneset_converter import translate_arpa_to_ipa_hybrid, translate_ipa_hybrid_to_standard

from typing import Tuple, List, Dict, Any
from loguru import logger

# Import các services
from ai.pronunciation.services.audio_service import AudioService
from ai.pronunciation.services.g2p_service import G2PService
from ai.pronunciation.services.asr_service import PhoneticASRService
from ai.pronunciation.services.alignment_service import AlignmentService
# from ai.pronunciation.services.transcript_service import TranscriptService
from ai.pronunciation.services.tts_service import TTSService

# Import MinIO Client
from ai.pronunciation.core.minio_client import MinioClient


class Pronunciation(BaseAudioAssessor):
    """
    Class Controller: Điều phối ASR, G2P, Alignment, và TTS.
    """
    
    def __init__(self):
        super().__init__()
        # Khởi tạo tất cả các service (chúng sẽ tự tải model)
        self.audio_service = AudioService()
        self.g2p_service = G2PService()
        self.asr_service = PhoneticASRService()
        self.alignment_service = AlignmentService()
        # self.transcript_service = TranscriptService()
        self.tts_service = TTSService()


    def load_model(self):
        logger.info("Đánh dấu models đã sẵn sàng.")
        self.loaded = True
    
    def unload_model(self):
        try:
            if logger is not None:
                logger.info("Đánh dấu models chưa sẵn sàng.")
            self.loaded = False
        except:
            pass
    
    async def process_pronunciation_assessment_auto(
        self, 
        audio_bytes: bytes,
        transcript: str,
        language: str = "en"
    ) -> str:
        """
        Pipeline đánh giá pronunciation với transcript đã có
        
        Flow:
        1. Save audio -> file
        2. Grammar LLM -> corrected_text (Bỏ)
        3. Use corrected_text để assess pronunciation
        
        Args:
            audio_bytes: Audio file bytes
            transcript: Raw transcript (chưa được chỉnh grammar)
            language: Language code (default: en)
            
        Returns:
            error_description: JSON string mô tả lỗi phát âm
        """
        self.check_model_loaded()
        
        session_id = str(uuid.uuid4())[:8]
        logger.info(f"\n{'='*60}")
        logger.info(f"Session (AUTO): {session_id}")
        logger.info(f"{'='*60}")
        
        try:
            # --- BƯỚC 0: Lưu audio và correct grammar ---
            logger.info("\n--- BƯỚC 0: Lưu audio và correct grammar ---")
            
            # 0a. Lưu audio
            audio_file_path = self.audio_service.save_audio_bytes(
                audio_bytes, session_id, optimize=True
            )
            if not audio_file_path:
                return json.dumps({
                    "status": "error",
                    "message": "Lỗi: Không thể lưu audio.",
                    "errors": {},
                    "overall_score": 0.0
                }, ensure_ascii=False)
            
            # 0b. Correct grammar cho transcript
            logger.info(f"Raw transcript: {transcript}")
            # corrected_transcript = await self.transcript_service.correct_grammar(transcript)
            
            # if not corrected_transcript:
            #     logger.warning("Grammar correction failed, using raw transcript")
            #     corrected_transcript = transcript
            
            # logger.info(f"✓ Corrected transcript: {transcript}")
            
            # --- BƯỚC 1-5: Assess pronunciation với transcript đã correct ---
            return await self._assess_with_transcript(
                audio_file_path, transcript, session_id
            )
            
        except Exception as e:
            logger.error(f"Lỗi khi xử lý: {str(e)}", exc_info=True)
            self.audio_service.cleanup_session_files(session_id)
            return json.dumps({
                "status": "error",
                "message": f"Lỗi hệ thống: {str(e)}",
                "errors": {},
                "overall_score": 0.0
            }, ensure_ascii=False)
    
    async def _assess_with_transcript(
        self,
        audio_file_path: str,
        transcript: str,
        session_id: str
    ) -> str:
        """
        Core assessment logic (reusable for both manual and auto modes)
        """
        try:
            # --- BƯỚC 1: ASR Âm vị ---
            logger.info("\n--- BƯỚC 1: Xử lý Audio ---")
            hyp_list_ipa = self.asr_service.transcribe_audio_to_phonemes(audio_file_path)
            
            # --- BƯỚC 2: G2P ---
            logger.info("\n--- BƯỚC 2: Xử lý Text ---")
            ref_list_arpa, word_map = self.g2p_service.generate_phoneme_map(transcript)
            ref_list_ipa = [translate_arpa_to_ipa_hybrid(p) for p in ref_list_arpa]
            
            # --- BƯỚC 3: Alignment ---
            logger.info("\n--- BƯỚC 3: Phân tích Alignment ---")
            errors = self.alignment_service.align_phonemes(ref_list_ipa, hyp_list_ipa)

            # --- BƯỚC 4: Format errors ---
            logger.info("\n--- BƯỚC 4: Phân tích lỗi ---")
            error_description = self._format_error_string(
                errors, word_map, ref_list_ipa, hyp_list_ipa
            )
            logger.info(f"Lỗi phát hiện:\n{error_description}")
            
            # --- BƯỚC 5: Tạo audio từ phát âm sai và upload lên MinIO ---
            logger.info("\n--- BƯỚC 5: Tạo audio từ phát âm sai và upload lên MinIO ---")
            audio_urls = {}  # {"word": "url"}
            
            if errors:
                # Trích xuất các từ bị phát âm sai
                mispronounced_words = self._extract_mispronounced_words(errors, word_map)
                if mispronounced_words:
                    logger.info(f"Các từ phát âm sai: {', '.join(mispronounced_words)}")
                    
                    # Tạo audio output directory NGOÀI session folder
                    audio_output_dir = os.path.join(
                        os.path.dirname(os.path.dirname(audio_file_path)),  # Lên 2 cấp
                        "audio_corrected",
                        session_id
                    )
                    os.makedirs(audio_output_dir, exist_ok=True)
                    
                    # Khởi tạo MinIO client
                    minio_client = MinioClient.get_instance()
                    
                    # Tạo riêng audio file cho MỖI từ
                    for word in mispronounced_words:
                        word_lower = word.lower()
                        tts_output_path = os.path.join(audio_output_dir, f"{word_lower}_{session_id}.wav")
                        
                        # Object name trong MinIO: pronunciation/{word}.wav
                        minio_object_name = f"pronunciation/{word_lower}.wav"
                        
                        # Kiểm tra xem file đã tồn tại trong MinIO chưa
                        if minio_client.audio_exists(minio_object_name):
                            logger.info(f"✓ Audio already exists in MinIO: {minio_object_name}")
                            # Lấy public URL cho file đã có
                            audio_url = minio_client.get_public_audio_url(minio_object_name)
                            audio_urls[word] = audio_url
                        else:
                            # Tạo audio mới bằng TTS cho từ đơn
                            success = await self.tts_service.synthesize_single_word(
                                word=word,
                                output_path=tts_output_path,
                                speed=0.9  # Tốc độ chậm hơn để phát âm rõ
                            )
                            
                            if success:
                                logger.info(f"✓ Audio created: {tts_output_path}")
                                
                                # Upload lên MinIO
                                try:
                                    with open(tts_output_path, "rb") as audio_file:
                                        audio_bytes = audio_file.read()
                                    
                                    minio_client.upload_audio(
                                        file_data=audio_bytes,
                                        object_name=minio_object_name,
                                        content_type="audio/wav"
                                    )
                                    
                                    # Lấy public URL
                                    audio_url = minio_client.get_public_audio_url(minio_object_name)
                                    audio_urls[word] = audio_url
                                    logger.info(f"✓ Uploaded to MinIO: {minio_object_name}")
                                    
                                    # Xóa file local sau khi upload
                                    os.remove(tts_output_path)
                                    
                                except Exception as e:
                                    logger.error(f"❌ Failed to upload audio to MinIO: {e}")
                            else:
                                logger.warning(f"⚠ Failed to create TTS audio for: {word}")
            else:
                logger.info("Không có lỗi phát âm, bỏ qua bước tạo TTS audio")

            # Cleanup session files (không ảnh hưởng đến TTS audio ở audio_corrected/)
            self.audio_service.cleanup_session_files(session_id)
            
            # Parse error_description để thêm audio_urls
            result = json.loads(error_description)
            result["audio_urls"] = audio_urls
            
            logger.info(f"\n{'='*60}")
            logger.info(f"✅ Hoàn tất session: {session_id}")
            logger.info(f"Audio URLs: {audio_urls}")
            logger.info(f"{'='*60}\n")
            
            return json.dumps(result, ensure_ascii=False, indent=2)

        except Exception as e:
            logger.error("Lỗi khi xử lý: {}", str(e).replace('{', '{{').replace('}', '}}'), exc_info=True)
            raise

    def _format_error_string(
        self, 
        errors: List[Dict[str, Any]], 
        word_map: Dict[str, List[int]], 
        ref_list: List[str], 
        hyp_list: List[str]
    ) -> str:
        """
        Chuyển danh sách lỗi (từ AlignmentService) thành JSON string
        
        Returns:
            JSON string với format:
            {
                "status": "error" | "perfect",
                "errors": {
                    "WORD1": "mô tả lỗi",
                    "WORD2": "mô tả lỗi"
                }
            }
        """
        if not errors:
            return json.dumps({
                "status": "perfect",
                "message": "Tuyệt vời! Không phát hiện lỗi sai nào.",
                "errors": {},
                "overall_score": 100.0
            }, ensure_ascii=False)
        
        # Tạo một map ngược: Index -> Word
        index_to_word_map = {}
        for word, indices in word_map.items():
            for idx in indices:
                index_to_word_map[idx] = word
                
        error_by_word = {} # { "FUNNY": ["lỗi 1", "lỗi 2"], "STORY": ["lỗi 3"] }
        for error in errors:
            # Tìm xem lỗi này thuộc từ nào
            word_name = index_to_word_map.get(error["ref_index"])
            
            if word_name not in error_by_word:
                error_by_word[word_name] = []
            
            # Định dạng chi tiết lỗi
            err_type = error["type"]
            
            # Chuyển ref_phonemes và hyp_phonemes sang IPA chuẩn
            ref_phonemes_hybrid = " ".join(error["ref_phonemes"])
            hyp_phonemes_hybrid = " ".join(error["hyp_phonemes"])
            
            # Chuyển đổi sang IPA Standard
            ref_phonemes = translate_ipa_hybrid_to_standard(ref_phonemes_hybrid)
            hyp_phonemes = translate_ipa_hybrid_to_standard(hyp_phonemes_hybrid)
            
            if err_type == 'substitute':
                error_by_word[word_name].append(
                    f"bạn đã phát âm /{ref_phonemes}/ thành âm /{hyp_phonemes}/"
                )
            elif err_type == 'delete':
                error_by_word[word_name].append(
                    f"bạn đã thiếu âm /{ref_phonemes}/"
                )
            elif err_type == 'insert':
                error_by_word[word_name].append(
                    f"bạn đã thêm âm /{hyp_phonemes}/"
                )
        
        # Tạo dict kết quả với key là từ, value là mô tả lỗi
        error_descriptions = {}
        for word, err_list in error_by_word.items():
            error_descriptions[word] = ", ".join(err_list)
        
        # Tính overall score
        total_phonemes = len(ref_list)
        overall_score = self._calculate_pronunciation_score(errors, total_phonemes)
        
        result = {
            "status": "error",
            "message": f"Phát hiện {len(error_descriptions)} từ phát âm sai.",
            "errors": error_descriptions,
            "overall_score": overall_score
        }
            
        return json.dumps(result, ensure_ascii=False, indent=2)

    def _calculate_pronunciation_score(
        self,
        errors: List[Dict[str, Any]],
        total_phonemes: int
    ) -> float:
        """Tính điểm pronunciation dựa trên số lỗi và loại lỗi
        
        Args:
            errors: Danh sách lỗi từ alignment
            total_phonemes: Tổng số phonemes trong transcript
            
        Returns:
            Score từ 0-100
        """
        if not errors:
            return 100.0
        
        # Trọng số cho từng loại lỗi
        error_weights = {
            'substitute': 1.0,  # Lỗi thay thế - nghiêm trọng nhất
            'delete': 0.8,      # Lỗi bỏ sót
            'insert': 0.6       # Lỗi thêm vào - nhẹ nhất
        }
        
        # Tính tổng penalty
        total_penalty = 0
        for error in errors:
            error_type = error.get('type', 'substitute')
            weight = error_weights.get(error_type, 1.0)
            total_penalty += weight
        
        # Tính error rate
        if total_phonemes == 0:
            return 0.0
        
        error_rate = (total_penalty / total_phonemes) * 100
        
        # Score = 100 - error_rate, nhưng không âm
        score = max(0, 100 - error_rate)
        
        return round(score, 2)
    
    def _extract_mispronounced_words(
        self,
        errors: List[Dict[str, Any]],
        word_map: Dict[str, List[int]]
    ) -> List[str]:
        """Trích xuất danh sách các từ bị phát âm sai
        
        Args:
            errors: Danh sách lỗi từ alignment
            word_map: Map từ word -> phoneme indices
            
        Returns:
            List các từ bị phát âm sai (unique)
        """
        # Tạo map ngược: Index -> Word
        index_to_word_map = {}
        for word, indices in word_map.items():
            for idx in indices:
                index_to_word_map[idx] = word
        
        # Lấy danh sách từ bị lỗi (unique)
        mispronounced = set()
        for error in errors:
            word = index_to_word_map.get(error["ref_index"])
            if word:
                mispronounced.add(word)
        
        return list(mispronounced)
    
    def evaluate(self, audio_file_path: str):
        raise NotImplementedError("Đã chuyển sang pipeline mới.")
    

if __name__ == "__main__":
    # Test nhanh
    import asyncio
    
    pronunciation_model = Pronunciation()
    pronunciation_model.load_model()
    
    async def test():
        with open("/home/nguyenhuynh/Documents/english-ai/ai/ai/pronunciation/audio/user_test.wav", "rb") as f:
            audio_bytes = f.read()
        
        transcript = "Tell me a funny story"
        
        result_json = await pronunciation_model.process_pronunciation_assessment_auto(
            audio_bytes=audio_bytes,
            transcript=transcript,
            language="en"
        )
        
        print("Kết quả đánh giá:")
        print(result_json)
    
    asyncio.run(test())