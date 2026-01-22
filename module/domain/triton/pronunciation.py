import asyncio
import io
import os
import tempfile
from dataclasses import dataclass
from typing import List, Dict, Any, Optional

import numpy as np
import scipy.io.wavfile as wavfile
from loguru import logger
from settings import settings

from module.database.minio_client import MinioClient
from module.domain.helper.alignment import align_phonemes
from module.domain.helper.pronunciation_helpers import (
    extract_mispronounced_words,
    format_errors_and_score,
    should_skip_tts,
)
from module.domain.helper.transcript_to_ipa import get_ipa_from_llm

@dataclass
class PronunciationAssessmentResult:
    """Response from pronunciation assessment"""

    success: bool
    status: str
    message: str
    errors: dict
    overall_score: float
    audio_urls: dict
    words: list = None  # List of word-level assessment details


class PronunciationMixin:
    """
    Mixin for Pronunciation Assessment functionality.
    """

    async def asr_audio_to_phonemes(self, audio_bytes: bytes) -> List[str]:
        """
        Send audio to Triton ASR via gRPC, receive normalized IPA phonemes

        Args:
            audio_bytes: WAV audio as bytes

        Returns:
            List of normalized standard IPA phonemes
        """
        try:
            # Load audio using scipy
            try:
                sample_rate, audio_data = wavfile.read(io.BytesIO(audio_bytes))
            except ValueError as wav_err:
                logger.info(
                    "Audio not in WAV format for ASR; attempting ffmpeg decode fallback (%s)",
                    wav_err,
                )
                wav_bytes = self._convert_audio_to_wav(audio_bytes)
                sample_rate, audio_data = wavfile.read(io.BytesIO(wav_bytes))

            # Convert to float32 and normalize to [-1, 1]
            if audio_data.dtype == np.int16:
                audio_data = audio_data.astype(np.float32) / 32768.0
            elif audio_data.dtype == np.int32:
                audio_data = audio_data.astype(np.float32) / 2147483648.0

            # Resample to 16kHz if needed
            if sample_rate != 16000:
                ratio = 16000 / sample_rate
                new_length = int(len(audio_data) * ratio)
                indices = (np.arange(new_length) / ratio).astype(np.int32)
                audio_data = audio_data[indices]

            # Ensure 1D array
            if audio_data.ndim > 1:
                audio_data = audio_data.mean(axis=1)

            logger.debug(
                f"Audio loaded: shape={audio_data.shape}, dtype={audio_data.dtype}"
            )

            # Add batch dimension
            input_values = audio_data.reshape(1, -1).astype(np.float32)

            # Triton inference using correct client module
            inputs = [
                self._create_infer_input("input_values", input_values.shape, "FP32")
            ]
            inputs[0].set_data_from_numpy(input_values)
            outputs = [self._create_infer_output("phonemes")]

            # Run in thread pool
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.client.infer(
                    model_name="asr_wav2vec2", inputs=inputs, outputs=outputs
                ),
            )

            # Parse result (Triton returns normalized phonemes as string)
            phonemes_str = response.as_numpy("phonemes")[0].decode("utf-8")
            phonemes = [p.strip() for p in phonemes_str.split() if p.strip()]

            logger.debug(f"ASR phonemes (normalized): {phonemes}")
            return phonemes

        except Exception as e:
            logger.error(f"ASR error: {e}", exc_info=True)
            return []

    async def pronunciation_assessment(
        self, audio_data: bytes, stt_text: str
    ) -> PronunciationAssessmentResult:
        """
        Full pronunciation assessment pipeline using pure gRPC

        Flow:
        1. ASR (gRPC to Triton) → Normalized Standard IPA
        2. LLM → Reference Standard IPA
        3. Alignment (local helper) → Errors
        4. Scoring (local helper) → Final score
        5. TTS (gRPC to Triton) for mispronounced words → Audio URLs

        Args:
            audio_data: Audio bytes (WAV format)
            stt_text: Transcript text from STT

        Returns:
            PronunciationAssessmentResult with assessment results
        """

        logger.info(f"Starting pronunciation assessment")
        logger.info(f"Audio: {len(audio_data)} bytes, Text: '{stt_text}'")

        try:
            # STEP 1: ASR via gRPC
            logger.info("STEP 1: ASR inference via Triton gRPC")
            hyp_list_ipa = await self.asr_audio_to_phonemes(audio_data)

            if not hyp_list_ipa:
                raise ValueError("ASR returned empty phonemes")

            logger.info(f"✓ ASR phonemes (normalized): {hyp_list_ipa}")

            # STEP 2: LLM IPA Generation
            logger.info("STEP 2: LLM generates reference IPA")
            ipa_data_from_llm = await get_ipa_from_llm(stt_text)

            if not ipa_data_from_llm:
                raise ValueError("LLM failed to generate IPA")

            # Build reference phoneme list and word map
            ref_list_ipa = []
            word_map = {}
            word_locations = []
            current_idx = 0

            for word, phonemes in ipa_data_from_llm.items():
                start_index = current_idx
                indices = []
                for p in phonemes:
                    ref_list_ipa.append(p)
                    indices.append(current_idx)
                    current_idx += 1
                
                end_index = current_idx
                word_upper = word.upper()
                word_map[word_upper] = indices
                
                word_locations.append({
                    "word": word_upper,
                    "start_index": start_index,
                    "end_index": end_index,
                    "phonemes": phonemes
                })

            logger.info(f"✓ Reference IPA: {ref_list_ipa}")
            logger.info(f"✓ Word map: {word_map}")

            # STEP 3: Alignment
            logger.info("STEP 3: Align phonemes (local)")
            errors = align_phonemes(ref_list_ipa, hyp_list_ipa)
            logger.info(f"✓ Alignment errors: {len(errors)}")

            # STEP 4: Scoring & Formatting
            logger.info("STEP 4: Calculate score and format errors")
            result = format_errors_and_score(errors, word_locations, ref_list_ipa)

            logger.info(
                f"✓ Assessment complete: {result['status']}, score={result['overall_score']}"
            )

            # STEP 5: TTS + MinIO Upload for Mispronounced Words (PARALLEL)
            logger.info("STEP 5: Generate TTS audio for mispronounced words (parallel)")
            audio_urls = {}

            if errors:
                mispronounced_words = extract_mispronounced_words(errors, word_map)

                if mispronounced_words:
                    logger.info(f"Mispronounced: {', '.join(mispronounced_words)}")

                    minio_client = MinioClient.get_instance()
                    
                    # Separate words that need TTS vs already cached
                    words_need_tts = []
                    for word in mispronounced_words:
                        if should_skip_tts(word):
                            logger.info(f"Skipping TTS for function/filler word: {word}")
                            continue

                        word_lower = word.lower()
                        minio_object_name = f"{settings.MINIO_AUDIO_FOLDER}/pronunciation/{word_lower}.wav"
                        
                        if minio_client.audio_exists(minio_object_name):
                            logger.info(f"✓ Audio exists in MinIO: {minio_object_name}")
                            audio_url = minio_client.get_public_audio_url(minio_object_name)
                            audio_urls[word] = audio_url
                        else:
                            words_need_tts.append(word)
                    
                    # Generate TTS for words not in cache (PARALLEL)
                    if words_need_tts:
                        logger.info(f"⚡ Generating TTS for {len(words_need_tts)} words in parallel...")
                        
                        async def generate_and_upload(word: str):
                            """Generate TTS and upload to MinIO for a single word"""
                            word_lower = word.lower()
                            try:
                                audio_bytes = await self.get_speech_from_word(word_lower)
                                logger.info(f"✓ TTS audio created: {word}")
                                
                                # Upload to MinIO (non-blocking)
                                loop = asyncio.get_event_loop()
                                full_object_name = await loop.run_in_executor(
                                    None,
                                    lambda: minio_client.upload_audio(
                                        file_data=audio_bytes,
                                        object_name=f"pronunciation/{word_lower}.wav",
                                        content_type="audio/wav",
                                    )
                                )
                                
                                audio_url = minio_client.get_public_audio_url(full_object_name)
                                logger.info(f"✓ Uploaded to MinIO: {full_object_name}")
                                return (word, audio_url)
                            except Exception as e:
                                logger.error(f"❌ Failed TTS/upload for {word}: {e}")
                                return (word, None)
                        
                        # Run all TTS tasks in parallel
                        tts_tasks = [generate_and_upload(w) for w in words_need_tts]
                        tts_results = await asyncio.gather(*tts_tasks, return_exceptions=True)
                        
                        # Collect results
                        for tts_item in tts_results:
                            if isinstance(tts_item, tuple) and tts_item[1] is not None:
                                word, audio_url = tts_item
                                audio_urls[word] = audio_url
                logger.info("No pronunciation errors, skipping TTS")

            # Update words list with audio URLs
            words_result = result.get("words", [])
            for word_info in words_result:
                word_text = word_info.get("word")
                # Look up URL (case-insensitive keys in audio_urls, try original case then title case then upper)
                # Note: keys in audio_urls came from mispronounced_words which came from word_map (upper)
                # Ideally, audio_urls keys are consistent with word_map keys.
                # Let's assume audio_urls keys are preserved from mispronounced_words set.
                if word_text and word_text in audio_urls:
                    word_info["audio_url"] = audio_urls[word_text]

            return PronunciationAssessmentResult(
                success=(result["status"] != "error"),
                status=result["status"],
                message=result["message"],
                errors={"words": result.get("words", [])},
                overall_score=result.get("overall_score", 0.0),
                audio_urls=audio_urls,
                words=result.get("words", []),
            )

        except Exception as e:
            logger.error(f"Pronunciation assessment error: {e}", exc_info=True)
            return PronunciationAssessmentResult(
                success=False,
                status="error",
                message=f"Error: {str(e)}",
                errors={"system": str(e)},
                overall_score=0.0,
                audio_urls={},
                words=[],
            )
