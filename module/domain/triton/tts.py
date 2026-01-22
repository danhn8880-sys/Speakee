import asyncio
import io
import numpy as np
import scipy.io.wavfile as wavfile
from loguru import logger

class TTSMixin:
    """
    Mixin for Text-to-Speech (TTS) functionality.
    """

    def _detect_tts_mode(self, text: str) -> str:
        """
        Check if text is a sentence or a word.
        Returns "sentence" or "word".
        """
        # Simple heuristic: if text has spaces, it's likely a sentence/phrase
        if len(text.strip().split()) > 1:
            return "sentence"
        return "word"

    async def get_speech_from_text(self, text: str) -> bytes:
        """
        TTS inference using Triton Chatterbox model via gRPC
        Auto-detects mode (sentence vs word) based on input text.

        Args:
            text: Text to synthesize

        Returns:
            Audio data as bytes (WAV format)
        """
        try:
            mode = self._detect_tts_mode(text)
            logger.info(f"TTS: mode={mode} (auto-detected), text='{text}'")

            # Prepare TEXT input (with batch dimension)
            text_input = np.array([[text.encode("utf-8")]], dtype=np.object_)
            text_tensor = self._create_infer_input("TEXT", text_input.shape, "BYTES")
            text_tensor.set_data_from_numpy(text_input)

            # Prepare MODE input (with batch dimension)
            mode_input = np.array([[mode.encode("utf-8")]], dtype=np.object_)
            mode_tensor = self._create_infer_input("MODE", mode_input.shape, "BYTES")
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
        """
        return await self.get_speech_from_text(text=word)

    async def get_speech_from_sentence(self, sentence: str) -> bytes:
        """
        Generate TTS audio for a full sentence
        """
        return await self.get_speech_from_text(text=sentence)
