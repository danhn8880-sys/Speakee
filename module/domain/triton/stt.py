import asyncio
import io
import time
import numpy as np
import scipy.io.wavfile as wavfile
from loguru import logger

class STTMixin:
    """
    Mixin for Speech-to-Text (STT) functionality.
    """

    async def get_text_from_audio(self, audio_data: bytes) -> str:
        """
        STT inference using Triton Whisper model via gRPC
        Pre-processing (Mel spectrogram generation) is now handled by the Triton server.

        Args:
            audio_data: Audio data as bytes (WAV or compressed formats like WebM/Opus)

        Returns:
            Response str
        """
        try:
            # Load audio using scipy (lightweight)
            stt_start_time = time.time()
            load_start = time.time()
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
                audio_np = audio_np.astype(np.float32) / 32767.0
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
            logger.info(f"  - Audio load/preprocess time: {time.time() - load_start:.4f}s")
            
            infer_start = time.time()

            # Prepare raw audio input for Triton
            # Expected input: "audio_data", shape=[-1], FP32
            # Add batch dimension: [1, length]
            input_audio = audio_np.reshape(1, -1)
            
            inputs = [
                self._create_infer_input("audio_data", input_audio.shape, "FP32")
            ]
            inputs[0].set_data_from_numpy(input_audio)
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
            logger.info(f"  - Inference time (including server-side preprocessing): {time.time() - infer_start:.4f}s")
            logger.info(f"  - Total STT time: {time.time() - stt_start_time:.4f}s")
            return transcription.strip()

        except Exception as e:
            logger.error(f"STT inference error: {e}", exc_info=True)
            return ""
