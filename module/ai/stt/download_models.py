#!/usr/bin/env python3
"""
Pre-download STT models to cache directory
Run this during Docker build to persist models in volumes
"""
import os
import sys
import whisper
from loguru import logger

# Model configurations
MODEL_NAME = os.getenv("MODEL_NAME", "openai/whisper-small.en")

def download_models():
    """Download Whisper model to cache directory"""
    cache_dir = os.getenv("TRANSFORMERS_CACHE", "/app/.cache/stt")
    
    logger.info(f"📥 Downloading STT models to: {cache_dir}")
    os.makedirs(cache_dir, exist_ok=True)
    
    try:
        # Extract model size from name (e.g., "openai/whisper-small.en" -> "small.en")
        model_size = MODEL_NAME.split("/")[-1] if "/" in MODEL_NAME else MODEL_NAME
        model_size = model_size.replace("whisper-", "")
        
        logger.info(f"⬇️  Downloading Whisper model: {model_size}")
        
        # Download Whisper model
        # Whisper uses its own cache directory
        whisper_model = whisper.load_model(model_size, download_root=cache_dir)
        
        logger.info(f"✓ Whisper model downloaded: {model_size}")
        
        # Clean up
        del whisper_model
        
    except Exception as e:
        logger.error(f"✗ Failed to download STT model: {e}")
        sys.exit(1)
    
    logger.info("🎉 STT model downloaded successfully!")
    return 0

if __name__ == "__main__":
    sys.exit(download_models())
