#!/usr/bin/env python3
"""
Pre-download pronunciation models to cache directory
Run this during Docker build to persist models in volumes
"""
import os
import sys
from transformers import AutoModel, AutoProcessor
from loguru import logger

# Model configurations
MODELS = {
    "wav2vec2": "facebook/wav2vec2-lv-60-espeak-cv-ft",
}

def download_models():
    """Download all required models to cache directory"""
    cache_dir = os.getenv("TRANSFORMERS_CACHE", "/app/.cache/pronunciation")
    
    logger.info(f"📥 Downloading models to: {cache_dir}")
    os.makedirs(cache_dir, exist_ok=True)
    
    for name, model_id in MODELS.items():
        try:
            logger.info(f"⬇️  Downloading {name}: {model_id}")
            
            # Download processor/tokenizer
            processor = AutoProcessor.from_pretrained(
                model_id,
                cache_dir=cache_dir
            )
            logger.info(f"✓ Processor downloaded: {name}")
            
            # Download model
            model = AutoModel.from_pretrained(
                model_id,
                cache_dir=cache_dir
            )
            logger.info(f"✓ Model downloaded: {name}")
            
            # Clean up to save memory during build
            del processor
            del model
            
        except Exception as e:
            logger.error(f"✗ Failed to download {name}: {e}")
            sys.exit(1)
    
    logger.info("🎉 All models downloaded successfully!")
    return 0

if __name__ == "__main__":
    sys.exit(download_models())
