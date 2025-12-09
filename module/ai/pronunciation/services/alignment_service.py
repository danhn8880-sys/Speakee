import jiwer
from typing import List, Dict, Any
from loguru import logger

class AlignmentService:
    def __init__(self):
        # jiwer không cần load model
        pass

    def align_phonemes(self, ref_list: List[str], hyp_list: List[str]) -> List[Dict[str, Any]]:
        """
        So sánh chuỗi phoneme Chuẩn (ref) và Giả thuyết (hyp).
        Trả về một danh sách các lỗi đã được phát hiện.
        """
        
        # 1. Dùng jiwer để xử lý alignment
        try: 
            # Chuyển list thành chuỗi để jiwer xử lý
            ref_str = " ".join(ref_list)
            hyp_str = " ".join(hyp_list)
            
            # Dùng process_words để alignment
            alignment_result = jiwer.process_words(ref_str, hyp_str)
            
            # Lấy danh sách alignments (mỗi item là WordOutput hoặc AlignmentChunk)
            alignments = alignment_result.alignments[0]  # Lấy alignment đầu tiên
            
        except Exception as e:
            logger.error(f"Lỗi khi chạy jiwer alignment: {e}", exc_info=True)
            return []
            
        errors = []
        
        # 2. Duyệt qua các alignment chunks
        for chunk in alignments:
            chunk_type = chunk.type  # 'equal', 'substitute', 'delete', 'insert'
            
            if chunk_type == 'equal':
                continue  # Bỏ qua nếu phát âm đúng

            # 3. Trích xuất lỗi
            ref_start_idx = chunk.ref_start_idx
            ref_end_idx = chunk.ref_end_idx
            hyp_start_idx = chunk.hyp_start_idx
            hyp_end_idx = chunk.hyp_end_idx
            
            ref_chunk = ref_list[ref_start_idx:ref_end_idx]
            hyp_chunk = hyp_list[hyp_start_idx:hyp_end_idx]
            
            errors.append({
                "type": chunk_type,  # 'substitute', 'delete', 'insert'
                "ref_index": ref_start_idx,  # Chỉ số lỗi bắt đầu
                "ref_phonemes": ref_chunk,
                "hyp_phonemes": hyp_chunk
            })
            
        logger.debug(f"Alignment errors found: {errors}")
        return errors