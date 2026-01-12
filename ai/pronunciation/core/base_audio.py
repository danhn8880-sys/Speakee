import torch
from abc import ABC, abstractmethod
from loguru import logger

class BaseAudioAssessor(ABC):
    """
    Lớp cơ sở trừu tượng (Abstract Base Class) cho các model đánh giá audio.

    Bất kỳ class nào kế thừa từ lớp này PHẢI triển khai các phương thức:
    - load_model()
    - evaluate()
    """

    def __init__(self):
        """
        Khởi tạo trạng thái ban đầu. Model chưa được tải.
        """
        self.model = None
        self.processor = None # Có thể là processor, feature_extractor, tokenizer...
        self.device = None
        self.loaded = False # Cờ trạng thái để biết model đã được tải hay chưa
        logger.info("BaseAssessor initialized. Model is not loaded.")

    @abstractmethod
    def load_model(self):
        """
        Phương thức trừu tượng để tải model và processor vào bộ nhớ.
        Lớp con PHẢI định nghĩa lại (override) phương thức này.
        
        Trong phương thức này, lớp con nên:
        1. Xác định self.device (cuda hoặc cpu)
        2. Tải self.model và self.processor
        3. Chuyển model sang self.device
        4. Đặt self.loaded = True
        """
        pass

    def unload_model(self):
        """
        Giải phóng model và processor khỏi bộ nhớ (đặc biệt là VRAM).
        """
        if not self.loaded:
            logger.info("Model is already unloaded.")
            return
            
        logger.info("Unloading model and clearing cache...")
        try:
            # Xóa các đối tượng model và processor khỏi bộ nhớ
            if self.model:
                del self.model
                self.model = None
            
            if self.processor:
                del self.processor
                self.processor = None
            
            self.loaded = False
            
            # Quan trọng: Yêu cầu PyTorch giải phóng VRAM đã cache
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                
            logger.info("Model unloaded successfully.")
        except Exception as e:
            logger.info(f"Error during model unload: {e}")

    def check_model_loaded(self):
        """
        Hàm tiện ích để kiểm tra model đã sẵn sàng trước khi 'evaluate'.
        """
        if not self.loaded:
            raise RuntimeError(
                "Model is not loaded. Vui lòng gọi 'load_model()' trước khi đánh giá."
            )

    def __del__(self):
        """
        Hàm hủy (Destructor).
        Tự động gọi 'unload_model' khi đối tượng bị xóa (ví dụ: 'del assessor'
        hoặc khi chương trình kết thúc) để đảm bảo VRAM được giải phóng.
        """
        try:
            self.unload_model()
        except:
            # Bỏ qua mọi lỗi khi destructor chạy
            pass