import os
from loguru import logger

def setup_logger(name: str = __name__):
    # Đảm bảo thư mục logs tồn tại
    log_dir = os.getenv("LOG_DIR", "logs")
    os.makedirs(log_dir, exist_ok=True)
    
    # Log vào thư mục logs thay vì root directory
    log_file = os.path.join(log_dir, "app.log")
    logger.add(log_file, rotation="100 MB", retention="30 days", encoding="utf-8")
    return logger