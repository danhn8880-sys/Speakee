"""
TritonClient - Unified AI Services Client
Pure gRPC implementation for Triton Inference Server
Provides STT, TTS, and Pronunciation Assessment services
"""

import asyncio
import io
import os
import subprocess
import tempfile
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import librosa
import numpy as np
import scipy.io.wavfile as wavfile
import tritonclient.grpc as grpcclient
import tritonclient.http as httpclient
from loguru import logger

from module.database.minio_client import MinioClient
from module.domain.helper.alignment import align_phonemes
from module.domain.helper.pronunciation_helpers import (
    extract_mispronounced_words,
    format_errors_and_score,
)
from module.domain.helper.transcript_to_ipa import get_ipa_from_llm
from settings import settings

# ============= Response Dataclass =============


@dataclass
class PronunciationAssessmentResult:
    """Response from pronunciation assessment"""

    success: bool
    status: str
    message: str
    overall_score: float
    words: List[Dict[str, Any]] = None  # List of word feedback with IPA


# ============= TritonClient Class =============


class TritonClient:
    """
    Unified client for all AI services via Triton Inference Server

    Services:
    - STT (Speech-to-Text) using Whisper
    - TTS (Text-to-Speech) using Chatterbox
    - Pronunciation Assessment using Wav2Vec2
    """

    def __init__(self, url: str = None):
        """
        Initialize Triton client

        Args:
            url: Triton server URL (default: from env TRITON_GRPC_URL)
            url: Triton server URL (default: from env TRITON_GRPC_URL)
        """
        # Always use gRPC client for both dev and production
        # gRPC is more stable with asyncio and has better performance
        self.is_http = False
        self.url = url or settings.TRITON_GRPC_URL
        self.client = grpcclient.InferenceServerClient(url=self.url)
        self._client_module = grpcclient
        logger.info(f"TritonClient initialized with gRPC client: {self.url}")

    def _create_infer_input(self, name: str, shape: tuple, datatype: str):
        """Create InferInput using the correct client module"""
        return self._client_module.InferInput(name, shape, datatype)

    def _create_infer_output(self, name: str):
        """Create InferRequestedOutput using the correct client module"""
        return self._client_module.InferRequestedOutput(name)

    # ============= STT Service =============

    @staticmethod
    def _convert_audio_to_wav(audio_bytes: bytes) -> bytes:
        """
        Convert arbitrary compressed audio bytes (e.g., WebM/Opus) to WAV using ffmpeg.
        Returns WAV bytes (16kHz mono) suitable for downstream processing.
        """
        cmd = [
            "ffmpeg",
            "-loglevel",
            "error",
            "-i",
            "pipe:0",
            "-ar",
            "16000",
            "-ac",
            "1",
            "-f",
            "wav",
            "pipe:1",
        ]

        try:
            result = subprocess.run(
                cmd,
                input=audio_bytes,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        except FileNotFoundError as exc:
            raise RuntimeError("ffmpeg is required to decode WebM/Opus audio") from exc

        if result.returncode != 0:
            raise RuntimeError(
                f"ffmpeg conversion failed: {result.stderr.decode('utf-8', errors='ignore')}"
            )

        return result.stdout

    async def get_text_from_audio(self, audio_data: bytes) -> str:
        """
        STT inference using Triton Whisper model via gRPC

        Args:
            audio_data: Audio data as bytes (WAV or compressed formats like WebM/Opus)

        Returns:
            Response str
        """
        try:
            # Load audio using scipy (lightweight)
            try:
                sample_rate, audio_np = wavfile.read(io.BytesIO(audio_data))
            except ValueError as wav_err:
                logger.info(
                    "Audio not in WAV format; attempting ffmpeg decode fallback (%s)",
                    wav_err,
                )
                wav_bytes = self._convert_audio_to_wav(audio_data)
                sample_rate, audio_np = wavfile.read(io.BytesIO(wav_bytes))

            # Convert to float32 and normalize
            if audio_np.dtype == np.int16:
                audio_np = audio_np.astype(np.float32) / 32768.0
            elif audio_np.dtype == np.int32:
                audio_np = audio_np.astype(np.float32) / 2147483648.0

            # Resample to 16kHz if needed (simple nearest neighbor)
            if sample_rate != 16000:
                ratio = 16000 / sample_rate
                new_length = int(len(audio_np) * ratio)
                indices = (np.arange(new_length) / ratio).astype(np.int32)
                audio_np = audio_np[indices]

            # Ensure 1D array (mono)
            if audio_np.ndim > 1:
                audio_np = audio_np.mean(axis=1)

            logger.debug(
                f"Audio preprocessed: shape={audio_np.shape}, dtype={audio_np.dtype}"
            )

            # Compute mel spectrogram features
            # Whisper expects [80, 3000] mel features
            target_length = 480000  # 30 seconds at 16kHz
            if len(audio_np) < target_length:
                audio_np = np.pad(audio_np, (0, target_length - len(audio_np)))
            else:
                audio_np = audio_np[:target_length]

            # Use librosa for mel spectrogram
            mel_spec = librosa.feature.melspectrogram(
                y=audio_np, sr=16000, n_fft=400, hop_length=160, n_mels=80, fmax=8000
            )
            mel_spec = librosa.power_to_db(mel_spec, ref=np.max)
            mel_spec = (mel_spec + 40) / 40  # Normalize

            # Ensure shape is [80, 3000]
            if mel_spec.shape[1] < 3000:
                mel_spec = np.pad(mel_spec, ((0, 0), (0, 3000 - mel_spec.shape[1])))
            else:
                mel_spec = mel_spec[:, :3000]

            # Add batch dimension: [1, 80, 3000]
            input_features = mel_spec.reshape(1, 80, 3000).astype(np.float32)

            logger.debug(f"Mel features: shape={input_features.shape}")

            # Prepare inputs using correct client module
            inputs = [
                self._create_infer_input("input_features", input_features.shape, "FP32")
            ]
            inputs[0].set_data_from_numpy(input_features)
            outputs = [self._create_infer_output("TEXT")]

            # Run inference in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.client.infer(
                    model_name="whisper", inputs=inputs, outputs=outputs
                ),
            )

            # Get transcription text
            text_output = response.as_numpy("TEXT")[0]
            if isinstance(text_output, bytes):
                transcription = text_output.decode("utf-8")
            else:
                transcription = str(text_output)

            logger.info(f"✓ STT transcription: '{transcription}'")
            return transcription.strip()

        except Exception as e:
            logger.error(f"STT inference error: {e}", exc_info=True)
            return ""

    # ============= TTS Service =============

    async def get_speech_from_text(self, text: str, mode: str = "sentence") -> bytes:
        """
        TTS inference using Triton Chatterbox model via gRPC

        Args:
            text: Text to synthesize (sentence or single word)
            mode: "sentence" (default) or "word" (adds context + extracts word audio)

        Returns:
            Audio data as bytes (WAV format)
        """
        try:
            logger.info(f"TTS: mode={mode}, text='{text}'")

            # Prepare TEXT input (with batch dimension)
            text_input = np.array([[text.encode("utf-8")]], dtype=np.object_)
            text_tensor = self._create_infer_input("TEXT", text_input.shape, "BYTES")
            # HTTP client needs binary_data=True for BYTES type to avoid JSON serialization error
            if self.is_http:
                text_tensor.set_data_from_numpy(text_input, binary_data=True)
            else:
                text_tensor.set_data_from_numpy(text_input)

            # Prepare MODE input (with batch dimension)
            mode_input = np.array([[mode.encode("utf-8")]], dtype=np.object_)
            mode_tensor = self._create_infer_input("MODE", mode_input.shape, "BYTES")
            if self.is_http:
                mode_tensor.set_data_from_numpy(mode_input, binary_data=True)
            else:
                mode_tensor.set_data_from_numpy(mode_input)

            # Request AUDIO output
            outputs = [self._create_infer_output("AUDIO")]

            # Run inference in thread pool
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.client.infer(
                    model_name="tts_chatterbox",
                    inputs=[text_tensor, mode_tensor],
                    outputs=outputs,
                ),
            )

            # Get audio array
            audio_numpy = response.as_numpy("AUDIO")
            logger.info(f"TTS audio shape: {audio_numpy.shape}")

            # Convert to int16 WAV format
            audio_int16 = (audio_numpy * 32767).astype(np.int16)

            # Convert to WAV bytes
            wav_buffer = io.BytesIO()
            sample_rate = 24000  # Chatterbox output sample rate
            wavfile.write(wav_buffer, sample_rate, audio_int16.squeeze())
            wav_bytes = wav_buffer.getvalue()

            logger.info(f"✓ TTS returned {len(wav_bytes)} bytes (mode={mode})")
            return wav_bytes

        except Exception as e:
            logger.error(f"TTS inference error: {e}", exc_info=True)
            raise

    async def get_speech_from_word(self, word: str) -> bytes:
        """
        Generate TTS audio for a single word
        Uses word mode which adds context and extracts only the word

        Args:
            word: Single word to synthesize

        Returns:
            Audio data as bytes (WAV format)
        """
        return await self.get_speech_from_text(text=word, mode="word")

    async def get_speech_from_sentence(self, sentence: str) -> bytes:
        """
        Generate TTS audio for a full sentence

        Args:
            sentence: Sentence to synthesize

        Returns:
            Audio data as bytes (WAV format)
        """
        return await self.get_speech_from_text(text=sentence, mode="sentence")

    # ============= Pronunciation Assessment Service =============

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
            # Build reference phoneme list and word locations
            ref_list_ipa = []
            word_locations = []
            current_idx = 0

            # Split stt_text into words to maintain order (handling punctuation)
            import re

            words_in_text = re.findall(r"\b[\w']+\b", stt_text)

            for word in words_in_text:
                word_upper = word.upper()
                phonemes = ipa_data_from_llm.get(word_upper, [])

                # Fallback if LLM missed a word (rare but possible) or case mismatch
                if not phonemes:
                    # Try to find case-insensitive match from keys
                    for k, v in ipa_data_from_llm.items():
                        if k.upper() == word_upper:
                            phonemes = v
                            break

                # Still add word even if no phonemes (LLM missed it)
                # Mark it with empty phonemes so it appears in transcript
                start_idx = current_idx
                if phonemes:
                    for p in phonemes:
                        ref_list_ipa.append(p)
                        current_idx += 1
                end_idx = current_idx

                word_locations.append(
                    {
                        "word": word,
                        "start_index": start_idx,
                        "end_index": end_idx,
                        "phonemes": phonemes,  # May be empty if LLM missed
                    }
                )

            logger.info(f"✓ Reference IPA length: {len(ref_list_ipa)}")
            logger.info(f"✓ Word locations count: {len(word_locations)}")

            # STEP 3: Alignment
            logger.info("STEP 3: Align phonemes (local)")
            errors = align_phonemes(ref_list_ipa, hyp_list_ipa)
            logger.info(f"✓ Alignment errors: {len(errors)}")

            # STEP 4: Scoring & Formatting
            logger.info("STEP 4: Calculate score and format errors")
            # PASS word_locations instead of word_map
            result = format_errors_and_score(errors, word_locations, ref_list_ipa)

            logger.info(
                f"✓ Assessment complete: {result['status']}, score={result['overall_score']}"
            )

            # STEP 5: TTS + MinIO Upload for Mispronounced Words
            logger.info("STEP 5: Generate TTS audio for mispronounced words")
            audio_urls = {}

            # Use new 'words' list from result to find errors
            words_feedback = result.get("words", [])

            mispronounced_words = []
            for w in words_feedback:
                if w["is_error"]:
                    mispronounced_words.append(w["word"])

            # De-duplicate for TTS generation to save resources
            unique_mispronounced_words = list(set(mispronounced_words))

            if unique_mispronounced_words:
                logger.info(
                    f"Mispronounced unique words: {', '.join(unique_mispronounced_words)}"
                )

                minio_client = MinioClient.get_instance()
                temp_audio_dir = tempfile.mkdtemp(prefix="pronunciation_")

                for word in unique_mispronounced_words:
                    word_lower = word.lower()

                    # Skip if empty or trivial
                    if not word_lower:
                        continue

                    temp_audio_path = os.path.join(temp_audio_dir, f"{word_lower}.wav")
                    # Object name với folder prefix đã bao gồm từ settings
                    minio_object_name = (
                        f"{settings.MINIO_AUDIO_FOLDER}/pronunciation/{word_lower}.wav"
                    )

                    # Check if already exists in MinIO
                    if minio_client.audio_exists(minio_object_name):
                        logger.info(f"✓ Audio exists in MinIO: {minio_object_name}")
                        audio_url = minio_client.get_public_audio_url(minio_object_name)
                        audio_urls[word] = audio_url
                    else:
                        # Generate TTS audio
                        try:
                            audio_bytes = await self.get_speech_from_word(word)

                            # Save temp file
                            with open(temp_audio_path, "wb") as f:
                                f.write(audio_bytes)

                            logger.info(f"✓ TTS audio created: {word}")

                            # Upload to MinIO (use object name without prefix, upload_audio will add it)
                            full_object_name = minio_client.upload_audio(
                                file_data=audio_bytes,
                                object_name=f"pronunciation/{word_lower}.wav",
                                content_type="audio/wav",
                            )

                            # Get public URL using full object name returned from upload
                            audio_url = minio_client.get_public_audio_url(
                                full_object_name
                            )
                            audio_urls[word] = audio_url
                            logger.info(f"✓ Uploaded to MinIO: {full_object_name}")

                        except Exception as e:
                            logger.error(f"❌ Failed TTS/upload for {word}: {e}")

                # Clean up temp directory
                import shutil

                shutil.rmtree(temp_audio_dir, ignore_errors=True)
            else:
                logger.info("No pronunciation errors, skipping TTS")

            # Map audio URLs back to words_feedback
            for w in words_feedback:
                if w["word"] in audio_urls:
                    w["audio_url"] = audio_urls[w["word"]]

            return PronunciationAssessmentResult(
                success=(result["status"] != "error"),
                status=result["status"],
                message=result["message"],
                overall_score=result.get("overall_score", 0.0),
                words=words_feedback,
            )

        except Exception as e:
            logger.error(f"Pronunciation assessment error: {e}", exc_info=True)
            return PronunciationAssessmentResult(
                success=False,
                status="error",
                message=f"Error: {str(e)}",
                overall_score=0.0,
                words=[],
            )


# ============= Singleton Instance =============

triton_client = TritonClient()
