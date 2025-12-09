"""
Conversation Handler - Xử lý flow STT → Multi-Agent → TTS và quản lý chat history
"""

import asyncio
import base64
import io
import os
import socket
from datetime import datetime
from typing import Any, Dict, List, Optional

import httpx
import numpy as np
import soundfile as sf

from module.database.postgre.tables import Scenario
from module.database.redis_client import redis_client
from module.domain.agent.multi_agent import MultiAgentOrchestrator, RolePlayAgent
from module.domain.tts.inference import get_speech_from_text
from module.utils.log import setup_logger
from module.worker.tasks import process_conversation_message

from .config import ConversationConfig

logger = setup_logger(__name__)


class ConversationHandler:
    """Xử lý conversation flow: STT → Multi-Agent → TTS"""

    def __init__(
        self,
        config: ConversationConfig,
        scenario_data: Scenario,
        session_id: Optional[int] = None,
        initial_chat_history: Optional[List[Dict]] = None,
    ):
        self.config = config
        self.session_id = session_id  # Session ID cho Redis publish

        # Scenario data (required for multi-agent)
        self.scenario_data = scenario_data
        self.scenario_title = self.scenario_data.title
        self.ai_role = self.scenario_data.ai_role
        self.user_role = self.scenario_data.user_role
        self.extra_info = self.scenario_data.extra_description

        # Initialize AI components
        logger.info("Initializing AI components...")

        # Multi-Agent Orchestrator
        self.multi_agent = MultiAgentOrchestrator()
        logger.info("Multi-Agent Orchestrator initialized")

        # Get RolePlayAgent for opening message
        self.roleplay_agent = RolePlayAgent()

        # STT và TTS sẽ dùng API (không cần load model)
        # Use environment variables or auto-detect from imported modules

        def _get_stt_url():
            if os.getenv("STT_API_URL"):
                return os.getenv("STT_API_URL")
            if os.getenv("AI_STT_URL"):
                return os.getenv("AI_STT_URL")
            try:
                socket.gethostbyname("ai-stt")
                return "http://ai-stt:8002"
            except socket.gaierror:
                return "http://localhost:8002"

        def _get_tts_url():
            if os.getenv("TTS_API_URL"):
                return os.getenv("TTS_API_URL")
            if os.getenv("AI_TTS_URL"):
                return os.getenv("AI_TTS_URL")
            try:
                socket.gethostbyname("ai-tts")
                return "http://ai-tts:8003"
            except socket.gaierror:
                return "http://localhost:8003"

        self.stt_api_url = _get_stt_url()
        self.tts_api_url = _get_tts_url()
        logger.info(f"STT API: {self.stt_api_url}, TTS API: {self.tts_api_url}")

        # Conversation history (simple list format)
        self.conversation_history: List[Dict[str, str]] = []
        if initial_chat_history:
            for msg in initial_chat_history:
                role = msg.get("role", "user")
                content = msg.get("content", "")
                if role in ["user", "ai", "assistant"]:
                    self.conversation_history.append(
                        {"role": "user" if role == "user" else "ai", "content": content}
                    )

        # WebSocket handler để gửi text và audio (sẽ được set từ bên ngoài)
        self.websocket_handler = None

        # Buffer để lưu chat logs trước khi POST về backend
        self.pending_logs: List[Dict[str, Any]] = []

        # Processing lock
        self._processing = False

        logger.info("ConversationHandler initialized with multi-agent system")

    def set_websocket_handler(self, handler):
        """Set WebSocket handler để gửi text và audio"""
        self.websocket_handler = handler
        logger.info("WebSocket handler set")

    async def process_user_audio_webm(self, audio_bytes: bytes):
        """
        Xử lý audio WebM/Opus từ user: Gửi trực tiếp đến STT API

        Args:
            audio_bytes: WebM/Opus audio bytes
        """
        if self._processing:
            logger.warning("Already processing a request, skipping")
            return

        self._processing = True

        try:
            timestamp = datetime.utcnow().isoformat()

            # 1. STT - Gửi WebM/Opus trực tiếp đến STT API
            logger.info("Running STT with WebM/Opus audio...")
            await self._send_text_chunk({"type": "status", "content": "Listening..."})

            transcript = await self._run_stt_webm(audio_bytes)

            if not transcript or transcript.strip() == "":
                logger.info("Empty transcript, skipping")
                await self._send_text_chunk(
                    {"type": "status", "content": "No speech detected"}
                )
                return

            logger.info(f"Transcript: {transcript}")
            await self._send_text_chunk(
                {
                    "type": "user_transcript",
                    "content": transcript,
                    "timestamp": timestamp,
                }
            )

            # 2. Multi-Agent - Generate response
            logger.info("Generating AI response with multi-agent...")
            await self._send_text_chunk({"type": "status", "content": "Thinking..."})

            agent_result = await self._generate_ai_response(transcript)

            logger.info(
                f"Multi-Agent Result: relevant={not agent_result['is_not_relevant']}"
            )

            # 3. Handle response (relevant or not relevant)
            if agent_result["is_not_relevant"]:
                # Not relevant - send guidance message
                await self._send_text_chunk(
                    {
                        "type": "not_relevant",
                        "message": agent_result.get("not_relevant_message", ""),
                        "explanation": agent_result.get("explanation", ""),
                        "guidance": agent_result.get("guidance", ""),
                        "timestamp": datetime.utcnow().isoformat(),
                    }
                )

                # Still generate TTS for guidance message
                guidance_text = agent_result.get(
                    "guidance", agent_result.get("not_relevant_message", "")
                )
                if guidance_text:
                    await self._run_tts_and_stream(guidance_text)

                await self._send_text_chunk({"type": "status", "content": "Ready"})
                return

            # Relevant - send AI message and suggestion
            ai_message = agent_result["ai_message"]
            suggestion = agent_result.get("suggestion", "")

            logger.info(f"AI Message: {ai_message}")
            if suggestion:
                logger.info(f"Suggestion: {suggestion}")

            # Send AI response
            await self._send_text_chunk(
                {
                    "type": "ai_response",
                    "content": ai_message,
                    "timestamp": datetime.utcnow().isoformat(),
                }
            )

            # 4. TTS - Convert response to speech và stream
            logger.info("Generating speech...")
            await self._run_tts_and_stream(ai_message)

            # Send suggestion if available
            if suggestion:
                await self._send_text_chunk(
                    {
                        "type": "suggestion",
                        "content": suggestion,
                        "timestamp": datetime.utcnow().isoformat(),
                    }
                )

            # 5. Save to buffer để POST về backend sau
            self.pending_logs.append(
                {
                    "user_transcript": transcript,
                    "ai_text": ai_message,
                    "suggestion": suggestion,
                    "timestamp": timestamp,
                    "metadata": {
                        "audio_size": len(audio_bytes),
                        "is_not_relevant": agent_result.get("is_not_relevant", False),
                    },
                }
            )

            # 6. Publish vào Redis Queue (Worker sẽ consume và xử lý scoring)
            asyncio.create_task(
                self._publish_to_redis_queue(
                    user_audio=audio_bytes, user_text=transcript, ai_text=ai_message
                )
            )

            await self._send_text_chunk({"type": "status", "content": "Ready"})

        except Exception as e:
            logger.error(f"Error processing user audio: {e}", exc_info=True)
            await self._send_text_chunk(
                {"type": "error", "content": f"Error: {str(e)}"}
            )
        finally:
            self._processing = False

    async def process_user_speech(self, audio_data: np.ndarray):
        """
        Xử lý speech từ user: STT → Agent → TTS

        Args:
            audio_data: Audio data (numpy array, float32, 16kHz)
        """
        if self._processing:
            logger.warning("Already processing a request, skipping")
            return

        self._processing = True

        try:
            timestamp = datetime.utcnow().isoformat()

            # 1. STT - Convert speech to text
            logger.info("Running STT...")
            await self._send_text_chunk({"type": "status", "content": "Listening..."})

            transcript = await self._run_stt(audio_data)

            if not transcript or transcript.strip() == "":
                logger.info("Empty transcript, skipping")
                await self._send_text_chunk(
                    {"type": "status", "content": "No speech detected"}
                )
                return

            logger.info(f"Transcript: {transcript}")
            await self._send_text_chunk(
                {
                    "type": "user_transcript",
                    "content": transcript,
                    "timestamp": timestamp,
                }
            )

            # 2. Multi-Agent - Generate response
            logger.info("Generating AI response with multi-agent...")
            await self._send_text_chunk({"type": "status", "content": "Thinking..."})

            agent_result = await self._generate_ai_response(transcript)

            logger.info(
                f"Multi-Agent Result: relevant={not agent_result['is_not_relevant']}"
            )

            # 3. Handle response (relevant or not relevant)
            if agent_result["is_not_relevant"]:
                # Not relevant - send guidance message
                await self._send_text_chunk(
                    {
                        "type": "not_relevant",
                        "message": agent_result.get("not_relevant_message", ""),
                        "explanation": agent_result.get("explanation", ""),
                        "guidance": agent_result.get("guidance", ""),
                        "timestamp": datetime.utcnow().isoformat(),
                    }
                )

                # Still generate TTS for guidance message
                guidance_text = agent_result.get(
                    "guidance", agent_result.get("not_relevant_message", "")
                )
                if guidance_text:
                    await self._run_tts_and_stream(guidance_text)

                await self._send_text_chunk({"type": "status", "content": "Ready"})
                return

            # Relevant - send AI message and suggestion
            ai_message = agent_result["ai_message"]
            suggestion = agent_result.get("suggestion", "")

            logger.info(f"AI Message: {ai_message}")
            if suggestion:
                logger.info(f"Suggestion: {suggestion}")

            # Send AI response
            await self._send_text_chunk(
                {
                    "type": "ai_response",
                    "content": ai_message,
                    "timestamp": datetime.utcnow().isoformat(),
                }
            )

            # 4. TTS - Convert response to speech và stream
            logger.info("Generating speech...")
            await self._run_tts_and_stream(ai_message)

            # Send suggestion if available
            if suggestion:
                await self._send_text_chunk(
                    {
                        "type": "suggestion",
                        "content": suggestion,
                        "timestamp": datetime.utcnow().isoformat(),
                    }
                )

            # 5. Save to buffer để POST về backend sau
            self.pending_logs.append(
                {
                    "user_transcript": transcript,
                    "ai_text": ai_message,
                    "suggestion": suggestion,
                    "timestamp": timestamp,
                    "metadata": {
                        "audio_duration": len(audio_data)
                        / self.config.audio_sample_rate,
                        "is_not_relevant": agent_result.get("is_not_relevant", False),
                    },
                }
            )

            # 6. Publish vào Redis Queue (Worker sẽ consume và xử lý scoring)
            # Lưu ý: audio_data là numpy array, cần convert sang bytes
            wav_buffer = io.BytesIO()
            audio_int16 = (audio_data * 32767).astype(np.int16)
            sf.write(wav_buffer, audio_int16, 16000, format="WAV")
            user_audio_bytes = wav_buffer.getvalue()

            asyncio.create_task(
                self._publish_to_redis_queue(
                    user_audio=user_audio_bytes,
                    user_text=transcript,
                    ai_text=ai_message,
                )
            )

            await self._send_text_chunk({"type": "status", "content": "Ready"})

        except Exception as e:
            logger.error(f"Error processing user speech: {e}", exc_info=True)
            await self._send_text_chunk(
                {"type": "error", "content": f"Error: {str(e)}"}
            )
        finally:
            self._processing = False

    async def _run_stt_webm(self, audio_bytes: bytes) -> str:
        """
        Run STT trên WebM/Opus audio bytes sử dụng STT API

        Args:
            audio_bytes: WebM/Opus audio bytes

        Returns:
            Transcript text
        """
        try:
            # Call STT API với WebM/Opus format
            async with httpx.AsyncClient(timeout=30.0) as client:
                files = {"audio": ("audio.webm", audio_bytes, "audio/webm")}
                data = {"language": "en"}

                response = await client.post(
                    f"{self.stt_api_url}/transcribe", files=files, data=data
                )
                response.raise_for_status()

                result = response.json()

                # Extract text from response
                text = result.get("text", "")
                if isinstance(text, dict):
                    text = text.get("text", "")

                return text.strip()

        except Exception as e:
            logger.error(f"STT API error: {e}", exc_info=True)
            return ""

    async def _run_stt(self, audio_data: np.ndarray) -> str:
        """
        Run STT trên audio data sử dụng STT API

        Args:
            audio_data: Audio numpy array (float32, 16kHz)

        Returns:
            Transcript text
        """
        try:
            # Convert numpy array to WAV bytes
            # audio_data is float32, need to convert to int16 for WAV
            audio_int16 = (audio_data * 32767).astype(np.int16)

            # Create WAV file in memory
            wav_buffer = io.BytesIO()
            sf.write(wav_buffer, audio_int16, 16000, format="WAV")
            wav_bytes = wav_buffer.getvalue()

            # Call STT API
            async with httpx.AsyncClient(timeout=30.0) as client:
                files = {"audio": ("audio.wav", wav_bytes, "audio/wav")}
                data = {"language": "en"}

                response = await client.post(
                    f"{self.stt_api_url}/transcribe", files=files, data=data
                )
                response.raise_for_status()

                result = response.json()

                # Extract text from response
                text = result.get("text", "")
                if isinstance(text, dict):
                    text = text.get("text", "")

                return text.strip()

        except Exception as e:
            logger.error(f"STT API error: {e}", exc_info=True)
            return ""

    async def _generate_ai_response(self, user_message: str) -> Dict[str, Any]:
        """
        Generate AI response sử dụng Multi-Agent system

        Args:
            user_message: User's message

        Returns:
            Dict với keys: ai_message, suggestion, is_not_relevant, ...
        """
        try:
            # Call multi-agent orchestrator
            result = await self.multi_agent.process(
                user_message=user_message,
                scenario_title=self.scenario_title,
                ai_role=self.ai_role,
                user_role=self.user_role,
                extra_info=self.extra_info,
                conversation_history=self.conversation_history,
            )

            # Update conversation history
            self.conversation_history.append({"role": "user", "content": user_message})

            if not result.is_not_relevant:
                self.conversation_history.append(
                    {"role": "ai", "content": result.ai_message}
                )

            return {
                "ai_message": result.ai_message,
                "suggestion": result.suggestion,
                "is_not_relevant": result.is_not_relevant,
                "not_relevant_message": result.not_relevant_message,
                "explanation": result.explanation,
                "guidance": result.guidance,
            }

        except Exception as e:
            logger.error(f"Multi-Agent error: {e}", exc_info=True)
            return {
                "ai_message": "I apologize, but I encountered an error. Could you please repeat that?",
                "suggestion": "Try to rephrase your answer.",
                "is_not_relevant": False,
            }

    async def _run_tts_and_stream(self, text: str):
        """
        Generate TTS và stream audio về client sử dụng TTS API
        Sẽ được override trong conversation_controller để gửi qua WebSocket

        Args:
            text: Text to convert to speech
        """
        try:
            logger.info(f"Starting TTS generation for text: {text[:50]}...")
            # Call TTS API
            logger.info("Calling TTS API...")
            audio_bytes = await get_speech_from_text(text)
            logger.info(f"TTS API returned {len(audio_bytes)} bytes")

            # Send audio via WebSocket handler
            if self.websocket_handler:
                await self.websocket_handler.send_audio(audio_bytes)
                logger.info("Audio sent via WebSocket handler")
            else:
                logger.warning("WebSocket handler not set, cannot send audio")

        except Exception as e:
            logger.error(f"TTS API error: {e}", exc_info=True)
            raise  # Re-raise để caller biết có lỗi

    async def _send_text_chunk(self, data: Dict[str, Any]):
        """
        Send text chunk qua WebSocket handler
        Sẽ được override trong conversation_controller để gửi qua WebSocket

        Args:
            data: Dictionary to send as JSON
        """
        if not self.websocket_handler:
            logger.warning(
                f"WebSocket handler not set, cannot send text chunk: {data.get('type')}"
            )
            return

        try:
            await self.websocket_handler.send_text(
                data.get("content", ""),
                data.get("type", "ai_response"),
                data.get("timestamp"),
            )
            logger.info(f"Sent text chunk via WebSocket: {data.get('type')}")
        except Exception as e:
            logger.error(f"Error sending text chunk: {e}", exc_info=True)

    async def _generate_and_send_opening_message(self):
        """
        Generate và gửi câu mở đầu từ AI
        """
        try:
            logger.info("Generating opening message from AI...")

            # Generate opening message using RolePlayAgent
            opening_message = await self.roleplay_agent.generate_opening_message(
                scenario_title=self.scenario_title,
                ai_role=self.ai_role,
                user_role=self.user_role,
                extra_info=self.extra_info,
            )

            # Update conversation history
            self.conversation_history.append({"role": "ai", "content": opening_message})

            # Send text chunk to frontend
            logger.info("Sending text chunk to frontend...")
            await self._send_text_chunk(
                {
                    "type": "ai_response",
                    "content": opening_message,
                    "timestamp": datetime.now().isoformat(),
                }
            )
            logger.info("Text chunk sent")

            # Generate TTS and stream audio
            logger.info("Starting TTS generation and streaming...")
            await self._run_tts_and_stream(opening_message)

            logger.info("Opening message sent successfully")

        except Exception as e:
            logger.error(f"Error generating opening message: {e}", exc_info=True)

    async def _publish_to_redis_queue(
        self,
        user_audio: Optional[bytes] = None,
        user_text: Optional[str] = None,
        ai_audio: Optional[bytes] = None,
        ai_text: Optional[str] = None,
    ):
        """
        Gửi conversation message vào Celery task queue.
        Worker sẽ xử lý: scoring, save DB, upload MinIO.
        """
        if not self.session_id:
            logger.warning("Session ID not set, cannot publish to queue")
            return

        try:
            # Encode audio to base64 để gửi qua Celery (JSON serializable)
            user_audio_b64 = None
            ai_audio_b64 = None

            if user_audio:
                user_audio_b64 = base64.b64encode(user_audio).decode("utf-8")
            if ai_audio:
                ai_audio_b64 = base64.b64encode(ai_audio).decode("utf-8")

            # Gửi task vào Celery queue
            task = process_conversation_message.delay(
                session_id=self.session_id,
                user_text=user_text or "",
                ai_text=ai_text or "",
                user_audio_b64=user_audio_b64,
                ai_audio_b64=ai_audio_b64,
                timestamp=datetime.now().isoformat(),
            )

            logger.info(f"📤 Sent Celery task {task.id} for session {self.session_id}")
        except Exception as e:
            logger.error(f"Failed to send Celery task: {e}", exc_info=True)
            # Fallback: lưu vào pending_logs
            self.pending_logs.append(
                {
                    "user_transcript": user_text,
                    "ai_text": ai_text,
                    "timestamp": datetime.now().isoformat(),
                    "metadata": {"celery_failed": True},
                }
            )

    async def _flush_logs_to_backend(self):
        """POST pending logs về backend (fallback khi Redis không hoạt động)"""
        if not self.pending_logs:
            return

        logs_to_send = self.pending_logs.copy()
        self.pending_logs.clear()

        try:
            async with httpx.AsyncClient(
                timeout=self.config.backend_timeout_seconds
            ) as client:
                for log in logs_to_send:
                    response = await client.post(
                        f"{self.config.backend_api_url}/api/save_chat", json=log
                    )
                    response.raise_for_status()
                    logger.info(f"Saved chat log to backend: {response.status_code}")

        except Exception as e:
            logger.error(f"Failed to save logs to backend: {e}", exc_info=True)
            # Re-add logs to pending nếu failed
            self.pending_logs.extend(logs_to_send)

    async def cleanup(self):
        """Cleanup resources"""
        logger.info("Cleaning up ConversationHandler")

        # Flush any pending logs
        await self._flush_logs_to_backend()

        # No models to unload (using APIs)
        logger.info("ConversationHandler cleaned up")
