# module/domain/feedback/test_feedback.py

import asyncio
from pathlib import Path
from loguru import logger
import numpy as np
import scipy.io.wavfile as wavfile

from module.domain.feedback.feedback import Feedback


async def test():
    """Test Feedback pipeline"""
    pipeline = Feedback()

    # Read test audio
    project_root = Path(__file__).parent.parent.parent.parent
    audio_path = project_root / "module/domain/test/wrong.wav"

    if not audio_path.exists():
        logger.warning(f"⚠️ Audio file not found at {audio_path}")

        logger.info("Creating dummy silence audio...")
        sample_rate = 16000
        duration = 1.0
        data = np.zeros(int(sample_rate * duration), dtype=np.int16)
        wavfile.write(audio_path, sample_rate, data)

    with open(audio_path, "rb") as f:
        audio_data = f.read()

    # Test Case 1: Low Development (Short isolated response)
    logger.info("\n" + "=" * 70)
    logger.info("TEST 1: Short isolated response (Expected: Low Development)")
    logger.info("=" * 70)

    conversation_history_1 = [
        {"role": "ai", "content": "What do you like to do in your free time?"},
        {"role": "user", "content": "I like reading."},
        {
            "role": "ai",
            "content": "That's nice! What kind of books do you enjoy? Can you tell me more?",
        },
    ]

    result1 = await pipeline.analyze(
        user_audio=audio_data,
        user_text="I go to school yesterday.",
        conversation_history=conversation_history_1,
        language="en",
    )
    logger.info(result1)


if __name__ == "__main__":
    asyncio.run(test())
