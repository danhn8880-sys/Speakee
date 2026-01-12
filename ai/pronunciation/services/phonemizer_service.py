from typing import List, Tuple, Dict
import phonemizer
from phonemizer.separator import Separator
from loguru import logger

class PhonemizerService:
    def __init__(self):
        logger.info("Đang tải G2P model (phonemizer/espeak)...")
        try:
            self.backend = phonemizer.backend.EspeakBackend(
                language='en-us', 
                with_stress=True,
                language_switch='remove-flags' # <-- THÊM VÀO ĐÂY
            )
            self.separator = Separator()
            logger.info("G2P model (phonemizer) đã tải xong.")
        except Exception as e:
            # ... (xử lý lỗi) ...
            raise e
        
    def generate_phoneme_map(self, text: str) -> Tuple[List[str], Dict[str, List[int]]]:
        """
        Tạo ra danh sách âm vị IPA chuẩn VÀ bản đồ chỉ số.
        
        Returns:
            (
                List[str]: ['t', 'ˈ', 'ɛ', 'l', 'm', 'iː', ...],
                Dict[str, List[int]]: { 'TELL': [0, 1, 2], 'ME': [3, 4], ... }
            )
        """
        # Chuẩn hóa text (phonemizer nhạy cảm với dấu câu)
        clean_text = text.lower().strip().replace(".", "").replace(",", "")
        words = clean_text.split()
        
        reference_phonemes = [] # Danh sách phẳng
        word_to_index_map = {} # Bản đồ chỉ số
        current_index = 0
        
        for word in words:
            # 1. Gọi phonemize VỚI tham số 'separator'
            #    Nó sẽ trả về một DANH SÁCH CÁC DANH SÁCH, ví dụ: [['t', 'ˈ', 'ɛ', 'l']]
            phonemes_list = self.backend.phonemize(
                [word], 
                strip=True,
                separator=self.separator  # <-- TRUYỀN SEPARATOR VÀO ĐÂY
            )
            
            # 2. Lấy danh sách âm vị cho từ đầu tiên (và duy nhất)
            phonemes = phonemes_list[0] 
            
            word_indices = []
            
            for p in phonemes:
                # Bỏ qua các dấu cách (nếu có)
                if not p.strip():
                    continue 
                    
                word_indices.append(current_index)
                reference_phonemes.append(p)
                current_index += 1
                
            word_to_index_map[word.upper()] = word_indices
            
        logger.debug(f"G2P (IPA) Map: {word_to_index_map}")
        logger.debug(f"G2P (IPA) List: {reference_phonemes}")
        return reference_phonemes, word_to_index_map

if __name__ == "__main__":
    # Test nhanh PhonemizerService
    phonemizer_service = PhonemizerService()
    test_text = "Tell me a funny story."
    phonemes, index_map = phonemizer_service.generate_phoneme_map(test_text)
    print("Phonemes:", phonemes)
    print("Index Map:", index_map)