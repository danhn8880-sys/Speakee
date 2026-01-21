"""
TritonClient - Unified AI Services Client
Pure gRPC implementation for Triton Inference Server
Provides STT, TTS, and Pronunciation Assessment services

Refactored to module/domain/triton/ package.
"""

from module.domain.triton.base import TritonClientBase
from module.domain.triton.stt import STTMixin
from module.domain.triton.tts import TTSMixin
from module.domain.triton.pronunciation import PronunciationMixin, PronunciationAssessmentResult

class TritonClient(STTMixin, TTSMixin, PronunciationMixin, TritonClientBase):
    """
    Unified client for all AI services via Triton Inference Server

    Services:
    - STT (Speech-to-Text) using Whisper
    - TTS (Text-to-Speech) using Chatterbox
    - Pronunciation Assessment using Wav2Vec2
    """
    pass

# ============= Singleton Instance =============

triton_client = TritonClient()
