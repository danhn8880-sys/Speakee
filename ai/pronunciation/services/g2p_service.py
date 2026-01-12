from typing import List, Tuple, Dict
from g2p_en import G2p
from loguru import logger

class G2PService:
    def __init__(self):
        logger.info("Đang tải G2P model (g2p-en)...")
        self.g2p = G2p()
        logger.info("G2P model đã tải xong.")
        
    def generate_phoneme_map(self, text: str) -> Tuple[List[str], Dict[str, List[int]]]:
        """
        Tạo ra một danh sách âm vị phẳng VÀ một bản đồ chỉ số (index map)
        
        Returns:
            (
                List[str]: ['T', 'EH1', 'L', 'M', 'IY1', ...],
                Dict[str, List[int]]: { 'TELL': [0, 1, 2], 'ME': [3, 4], ... }
            )
        """
        # Chuẩn hóa text
        clean_text = text.upper().strip().replace(".", "").replace(",", "").replace("?", "").replace("!", "").replace(";", "").replace(":", "").replace("\"", "")
        words = clean_text.split()
        
        reference_phonemes = [] # Danh sách phẳng
        word_to_index_map = {} # Bản đồ chỉ số
        current_index = 0
        
        for word in words:
            phonemes = self.g2p(word)
            word_indices = []
            
            for i in range(len(phonemes)):
                word_indices.append(current_index)
                current_index += 1
                
            reference_phonemes.extend(phonemes)
            word_to_index_map[word] = word_indices
            
        logger.debug(f"G2P Map: {word_to_index_map}")
        return reference_phonemes, word_to_index_map

if __name__ == "__main__":
    # Test nhanh G2PService
    g2p_service = G2PService()
    test_text = "The boy and the dog." # Lỗi ghi đè từ 'the'
    phonemes, index_map = g2p_service.generate_phoneme_map(test_text)
    print("Phonemes:", phonemes)
    print("Index Map:", index_map)



"""
import requests

def get_ipa_online(word):
    url = f"https://api.dictionaryapi.dev/api/v2/entries/en/{word}"
    response = requests.get(url)
    
    if response.status_code == 200:
        data = response.json()
        # Lấy phần tử đầu tiên trong danh sách trả về
        first_result = data[0]
        
        # Tìm trong danh sách phonetics cái nào có chứa text (IPA)
        for phonetic in first_result.get('phonetics', []):
            if 'text' in phonetic:
                return phonetic['text'] # Trả về ví dụ: /hə'loʊ/
                
    return "Không tìm thấy IPA"

# Thử nghiệm
word_to_check = "hello"
print(f"IPA của {word_to_check} là: {get_ipa_online(word_to_check)}")
"""