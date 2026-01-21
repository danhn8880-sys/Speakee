import subprocess
import tritonclient.grpc as grpcclient
from loguru import logger
from settings import settings

class TritonClientBase:
    """
    Base client for Triton Inference Server handling connection and common utilities.
    """

    def __init__(self, url: str = None):
        """
        Initialize Triton client environment
        """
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
