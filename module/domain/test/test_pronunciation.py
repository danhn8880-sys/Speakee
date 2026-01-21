import asyncio
import os
import sys

# Add project root to path
sys.path.append(os.getcwd())

from module.domain.triton_client import TritonClient
from loguru import logger
from dotenv import load_dotenv

load_dotenv()

async def test_pronunciation_logic():
    client = TritonClient()
    
    # 1. Generate audio for "I like apple" (Intentionally different from text to cause error)
    # We use the client itself to generate the "user speech"
    spoken_text = "I like apple"
    target_text = "I like banana" # "banana" should be marked mispronounced
    
    logger.info(f"Generating input audio for text: '{spoken_text}'")
    try:
        # Generate audio using sentence mode
        audio_bytes = await client.get_speech_from_text(spoken_text)
        logger.info(f"Generated input audio: {len(audio_bytes)} bytes")
        
        # 2. Call pronunciation assessment with mismatched text
        logger.info(f"Running pronunciation assessment against target text: '{target_text}'")
        result = await client.pronunciation_assessment(audio_bytes, target_text)
        
        # 3. Inspect results
        logger.info("Assessment Result:")
        logger.info(f"Success: {result.success}")
        logger.info(f"Overall Score: {result.overall_score}")
        logger.info(f"Errors: {result.errors}")
        logger.info(f"Audio URLs: {result.audio_urls}")
        
        if "BANANA" in result.audio_urls:
            logger.info("✅ SUCCESS: 'BANANA' has a generated audio URL!")
            logger.info(f"URL: {result.audio_urls['BANANA']}")
        else:
            if not result.errors:
                 logger.warning("⚠️ No errors detected. Maybe ASR heard 'banana'?")
            else:
                 logger.error("❌ FAILURE: 'BANANA' needs pronunciation help but no URL returned.")
                 
    except Exception as e:
        logger.error(f"Test failed with exception: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_pronunciation_logic())
