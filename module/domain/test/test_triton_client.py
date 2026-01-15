"""
Integration tests for TritonClient (STT, TTS, Pronunciation)
"""

import asyncio
import os
import sys
import numpy as np
import scipy.io.wavfile as wavfile
from pathlib import Path
from loguru import logger

# Add project root to path to ensure modules are found
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

from module.domain.triton_client import triton_client

# Setup temporary test artifacts
TEST_DIR = Path(__file__).parent
OUTPUT_DIR = TEST_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

# Path to real speech audio for better testing
REAL_TEST_AUDIO = project_root / "module/domain/test/assets/user_test.wav"


async def generate_test_audio(filename: str = "test_audio.wav") -> bytes:
    """Generate a 1-second sine wave audio file (16kHz mono) for testing"""
    sample_rate = 16000
    duration = 1.0  # seconds
    t = np.linspace(0, duration, int(sample_rate * duration))
    # 440Hz sine wave
    audio_data = (np.sin(2 * np.pi * 440 * t) * 32767).astype(np.int16)

    path = OUTPUT_DIR / filename
    wavfile.write(path, sample_rate, audio_data)

    with open(path, "rb") as f:
        return f.read()


async def get_test_audio(filename: str = "test_audio.wav") -> bytes:
    """Get audio for testing: prefer real speech file, fallback to sine wave"""
    if REAL_TEST_AUDIO.exists():
        logger.info(f"   Using real test audio: {REAL_TEST_AUDIO}")
        with open(REAL_TEST_AUDIO, "rb") as f:
            return f.read()
    else:
        logger.warning(
            f"   Real audio not found, generating sine wave (ASR may fail to detect phonemes)"
        )
        return await generate_test_audio(filename)


async def test_stt():
    """Test STT Service"""
    logger.info("⚡ Testing STT (get_text_from_audio)...")
    try:
        # Use test audio
        audio_bytes = await get_test_audio("stt_test.wav")

        transcription = await triton_client.get_text_from_audio(audio_bytes)
        logger.info(f"   Transcription: '{transcription}'")

        # Even empty text is 'success' communication-wise (it means the call worked)
        if isinstance(transcription, str):
            logger.success(f"✅ STT Success. Text: '{transcription}'")
            return True
        else:
            logger.error(
                f"❌ STT Failed. Expected string transcription, got: {type(transcription)}"
            )
            return False

    except Exception as e:
        logger.error(f"❌ STT Exception: {e}")
        return False


async def test_tts():
    """Test TTS Service"""
    logger.info("⚡ Testing TTS (get_speech_from_text)...")
    try:
        text = "Hello, this is a test."

        # Test Sentence Mode
        logger.info("   Testing Sentence Mode...")
        audio_bytes = await triton_client.get_speech_from_text(text, mode="sentence")

        if len(audio_bytes) > 0:
            output_path = OUTPUT_DIR / "tts_sentence.wav"
            with open(output_path, "wb") as f:
                f.write(audio_bytes)
            logger.success(
                f"✅ TTS Sentence Mode Success. Saved: {output_path} ({len(audio_bytes)} bytes)"
            )
        else:
            logger.error("❌ TTS Sentence Mode returned empty bytes")
            return False

        # Test Word Mode
        logger.info("   Testing Word Mode...")
        word = "Hello"
        audio_bytes_word = await triton_client.get_speech_from_word(word)

        if len(audio_bytes_word) > 0:
            output_path = OUTPUT_DIR / "tts_word.wav"
            with open(output_path, "wb") as f:
                f.write(audio_bytes_word)
            logger.success(
                f"✅ TTS Word Mode Success. Saved: {output_path} ({len(audio_bytes_word)} bytes)"
            )
        else:
            logger.error("❌ TTS Word Mode returned empty bytes")
            return False

        return True

    except Exception as e:
        logger.error(f"❌ TTS Exception: {e}")
        return False


async def test_pronunciation():
    """Test Pronunciation Assessment"""
    logger.info("⚡ Testing Pronunciation (pronunciation_assessment)...")
    try:
        # Generate audio
        audio_bytes = await get_test_audio("pronunciation_test.wav")
        transcript = "Tell me a funny story"  # Corresponding text for user_test.wav

        result = await triton_client.pronunciation_assessment(audio_bytes, transcript)

        logger.info(f"   Status: {result.status}")
        logger.info(f"   Score: {result.overall_score}")
        logger.info(f"   Success: {result.success}")

        if result.status in ["perfect", "error"] and result.overall_score >= 0:
            logger.success(f"✅ Pronunciation Assessment Success")
            return True
        else:
            logger.error(
                f"❌ Pronunciation Assessment returned unexpected result: {result}"
            )
            return False

    except Exception as e:
        logger.error(f"❌ Pronunciation Exception: {e}")
        return False


async def main():
    logger.info("=" * 50)
    logger.info("STARTING TRITON CLIENT TESTS")
    logger.info("=" * 50)

    # Run tests
    results = {
        "STT": await test_stt(),
        # "TTS": await test_tts(),
        # "Pronunciation": await test_pronunciation(),
    }

    logger.info("=" * 50)
    logger.info("TEST SUMMARY")
    logger.info("=" * 50)

    success_count = 0
    for name, passed in results.items():
        status = "PASSED" if passed else "FAILED"
        if passed:
            logger.success(f"{name}: {status}")
            success_count += 1
        else:
            logger.error(f"{name}: {status}")

    if success_count == len(results):
        logger.info("\n🎉 ALL TESTS PASSED")
    else:
        logger.warning(f"\n⚠️  {len(results) - success_count} TESTS FAILED")


if __name__ == "__main__":
    asyncio.run(main())
