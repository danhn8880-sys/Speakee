import os

# Base directories
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, 'data')

DATA_DIR_AUDIO = os.path.join(DATA_DIR, 'users_audio')
CORRECTED_AUDIO_DIR = os.path.join(DATA_DIR, 'corrected_audio')
TEMP_DIR = os.path.join(DATA_DIR, 'temp')

# Model settings
GOP_MODEL_NAME = "facebook/wav2vec2-large-xlsr-53-english-pronunciation-evaluation-aod-cut-balance"
TARGET_SAMPLE_RATE = 16000  # Giảm xuống 8000 để nhanh hơn (nhưng ít chính xác hơn)

# MFA optimization settings
MFA_FAST_MODE = True  # Bật fast mode (giảm accuracy một chút)

# GOP scoring thresholds
GOP_ERROR_THRESHOLD = 0  # Điểm GOP < 0 là lỗi

# Create directories if not exist
os.makedirs(CORRECTED_AUDIO_DIR, exist_ok=True)
os.makedirs(TEMP_DIR, exist_ok=True)