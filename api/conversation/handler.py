"""
Conversation Handler - Xử lý flow STT → Multi-Agent → TTS và quản lý chat history
"""

import base64
import io
import os
import re
import socket
from datetime import datetime
from typing import Any, Dict, List, Optional
import asyncio

import httpx
import numpy as np
import soundfile as sf

from module.database.postgre.tables import Scenario
from module.domain.agent.multi_agent import MultiAgentOrchestrator, RolePlayAgent
from module.domain.tts.inference import get_speech_from_text
from module.utils.log import setup_logger
from module.worker.tasks import process_conversation_message

from .config import ConversationConfig

logger = setup_logger(__name__)


class SentenceBuffer:
    """Buffer tokens và yield sentences khi detect punctuation"""

    SENTENCE_ENDINGS = re.compile(r"[.!?]")

    def __init__(self):
        self.buffer = ""

    def add(self, token: str) -> Optional[str]:
        """
        Add token, return completed sentence if found.

        Args:
            token: Token string từ LLM

        Returns:
            Sentence string nếu đã tìm thấy punctuation, None nếu chưa
        """
        self.buffer += token
        # Check for sentence ending
        match = self.SENTENCE_ENDINGS.search(self.buffer)
        if match:
            end_idx = match.end()
            sentence = self.buffer[:end_idx].strip()
            self.buffer = self.buffer[end_idx:].lstrip()
            return sentence
        return None

    def flush(self) -> Optional[str]:
        """Return remaining buffer content"""
        if self.buffer.strip():
            remaining = self.buffer.strip()
            self.buffer = ""
            return remaining
        return None


class ConversationHandler:
    """Xử lý conversation flow: STT → Multi-Agent → TTS"""

    def __init__(
        self,
        config: ConversationConfig,
        scenario_data: Scenario,
        websocket_handler: "WebSocketConversationHandler",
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
        self.websocket_handler = websocket_handler

        # Processing lock
        self._processing = False

        # Track previous AI turn for saving (texts + audio bytes)
        self._last_ai_turn: Dict[str, list] = {"texts": [], "audio_bytes": []}

        logger.info("ConversationHandler initialized with multi-agent system")

    async def process_user_audio_webm(self, audio_bytes: bytes):
        """
        Xử lý audio WebM/Opus từ user: STT → Streaming Multi-Agent → TTS (streaming)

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

            # Update conversation history with user message
            self.conversation_history.append({"role": "user", "content": transcript})

            # Save previous AI turn + current user data to DB (fire-and-forget)
            if self._last_ai_turn["texts"]:
                asyncio.create_task(
                    self._publish_to_redis_queue(
                        user_audio=audio_bytes,
                        user_text=transcript,
                        ai_audio=self._last_ai_turn["audio_bytes"],
                        ai_text=self._last_ai_turn["texts"],
                    )
                )

            # 2. Multi-Agent Streaming - Generate response và TTS song song
            logger.info("Generating AI response with streaming multi-agent...")
            await self._send_text_chunk({"type": "status", "content": "Thinking..."})

            await self._generate_ai_response_streaming(transcript)

            await self._send_text_chunk({"type": "status", "content": "Ready"})

        except Exception as e:
            logger.error(f"Error processing user audio: {e}", exc_info=True)
            await self._send_text_chunk(
                {"type": "error", "content": f"Error: {str(e)}"}
            )
        finally:
            self._processing = False

    async def _generate_ai_response_streaming(self, user_message: str):
        """
        Generate AI response with streaming + TTS concurrent.

        Producer-Consumer Pattern để đảm bảo thứ tự:
        1. Producer: Stream tokens → buffer → put (index, sentence) vào queue
        2. TTS Workers: Lấy từ queue → gọi TTS → put result vào result_dict
        3. Sender: Gửi sentences theo thứ tự index (0, 1, 2, ...)
        """
        sentence_buffer = SentenceBuffer()
        sentence_queue: asyncio.Queue = asyncio.Queue()
        results: Dict[int, tuple] = {}  # {index: (sentence, audio_bytes, audio_base64)}
        next_to_send = [0]  # Use list for mutability in nested function
        sentence_index = [0]
        full_response = [""]
        done_producing = asyncio.Event()
        suggestion_holder = [None]

        # Collect sentences and audio for saving
        collected_sentences: list[str] = []
        collected_audio: list[bytes] = []

        async def tts_worker():
            """Worker: consume từ queue, gọi TTS, lưu vào results"""
            while True:
                try:
                    idx, sentence = await asyncio.wait_for(
                        sentence_queue.get(), timeout=0.1
                    )
                    logger.info(
                        f"TTS Worker processing sentence {idx}: {sentence[:30]}..."
                    )
                    audio_bytes = await get_speech_from_text(sentence)
                    audio_base64 = base64.b64encode(audio_bytes).decode("utf-8")
                    results[idx] = (sentence, audio_bytes, audio_base64)
                    sentence_queue.task_done()
                except asyncio.TimeoutError:
                    if done_producing.is_set() and sentence_queue.empty():
                        break
                except Exception as e:
                    logger.error(f"TTS Worker error: {e}", exc_info=True)
                    if done_producing.is_set() and sentence_queue.empty():
                        break

        async def sender():
            """Sender: gửi sentences theo thứ tự"""
            while True:
                if next_to_send[0] in results:
                    sentence, audio_bytes_chunk, audio_base64 = results.pop(
                        next_to_send[0]
                    )
                    # Store for later saving
                    collected_sentences.append(sentence)
                    collected_audio.append(audio_bytes_chunk)

                    await self.websocket_handler.websocket.send_json(
                        {
                            "type": "sentence_chunk",
                            "text": sentence,
                            "audio_base64": audio_base64,
                            "sentence_index": next_to_send[0],
                            "timestamp": datetime.now().isoformat(),
                        }
                    )
                    logger.info(f"Sent sentence_chunk {next_to_send[0]} via WebSocket")
                    next_to_send[0] += 1
                elif done_producing.is_set() and not results and sentence_queue.empty():
                    break
                else:
                    await asyncio.sleep(0.05)

        # Start workers (3 TTS workers for parallel processing)
        workers = [asyncio.create_task(tts_worker()) for _ in range(3)]
        sender_task = asyncio.create_task(sender())

        # Signal start
        await self.websocket_handler.websocket.send_json(
            {"type": "ai_streaming_start", "timestamp": datetime.now().isoformat()}
        )

        # Producer: stream tokens từ multi-agent
        async for event in self.multi_agent.process_streaming(
            user_message=user_message,
            scenario_title=self.scenario_title,
            ai_role=self.ai_role,
            user_role=self.user_role,
            extra_info=self.extra_info,
            conversation_history=self.conversation_history,
        ):
            event_type = event.get("type")

            if event_type == "not_relevant":
                # Handle not relevant case
                data = event.get("data", {})
                await self.websocket_handler.websocket.send_json(
                    {
                        "type": "not_relevant",
                        "message": data.get("message", ""),
                        "explanation": data.get("explanation", ""),
                        "guidance": data.get("guidance", ""),
                        "timestamp": datetime.now().isoformat(),
                    }
                )
                done_producing.set()
                break

            elif event_type == "token":
                token = event.get("content", "")
                full_response[0] += token
                sentence = sentence_buffer.add(token)
                if sentence:
                    await sentence_queue.put((sentence_index[0], sentence))
                    logger.info(
                        f"Queued sentence {sentence_index[0]}: {sentence[:30]}..."
                    )
                    sentence_index[0] += 1

            elif event_type == "suggestion":
                suggestion_holder[0] = event.get("content", "")

            elif event_type == "done":
                # Flush remaining buffer
                remaining = sentence_buffer.flush()
                if remaining:
                    await sentence_queue.put((sentence_index[0], remaining))
                    logger.info(
                        f"Queued final sentence {sentence_index[0]}: {remaining[:30]}..."
                    )
                done_producing.set()

        # Wait for all TTS workers and sender to complete
        await asyncio.gather(*workers, sender_task)

        # Update conversation history with AI message
        if full_response[0]:
            self.conversation_history.append(
                {"role": "ai", "content": full_response[0]}
            )

        # Send suggestion if available
        if suggestion_holder[0]:
            await self.websocket_handler.websocket.send_json(
                {
                    "type": "suggestion",
                    "content": suggestion_holder[0],
                    "timestamp": datetime.now().isoformat(),
                }
            )

        # Signal end
        await self.websocket_handler.websocket.send_json(
            {"type": "ai_streaming_end", "timestamp": datetime.now().isoformat()}
        )

        logger.info(f"Streaming completed: {sentence_index[0]} sentences")

        # Store this turn's AI data for saving when user responds
        self._last_ai_turn = {
            "texts": collected_sentences,
            "audio_bytes": collected_audio,
        }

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

    async def run_tts_and_stream(self, text: str) -> tuple[list[str], list[bytes]]:
        """
        Override để gửi audio qua WebSocket - STREAMING TỪNG CÂU
        Returns (sentences, audio_bytes_list) for storage.

        Flow mới (BE gửi text + audio cùng lúc):
        1. Split text thành sentences
        2. Với mỗi sentence:
            a. Gọi TTS cho sentence đó
            b. Gửi sentence_chunk với text + audio_base64 → FE
        3. FE nhận và bỏ vào queue để phát lần lượt
        """

        def split_into_sentences(text: str) -> list:
            """Split text thành các câu riêng biệt"""
            try:
                # Use a capture group to keep the delimiters (punctuation)
                # Split by . ! ? followed by optional space
                # But re.split with capture group returns [part, delimiter, part, delimiter...]
                parts = re.split(r"([.!?]+)", text)

                sentences = []
                current_sentence = ""

                for part in parts:
                    if not part:
                        continue

                    # If part is punctuation, append to current sentence and finish it
                    if re.match(r"^[.!?]+$", part):
                        current_sentence += part
                        sentences.append(current_sentence.strip())
                        current_sentence = ""
                    else:
                        # If we have a pending sentence (missing punctuation?), append it first?
                        # Actually, normally part is text.
                        # If current_sentence is not empty (e.g. from previous text part that didn't have punctuation?)
                        # Text: "Hello world" -> part="Hello world". cur="Hello world".
                        # Punct: "." -> cur="Hello world.". append.
                        # Next: " How are you" -> part=" How are you". cur=" How are you".
                        if current_sentence:
                            sentences.append(current_sentence.strip())

                        current_sentence = part

                # Append any remaining text
                if current_sentence:
                    sentences.append(current_sentence.strip())

                # Filter empty
                return [s for s in sentences if s]
            except Exception as e:
                logger.error(f"Error splitting sentences: {e}")
                return [text]

        collected_sentences: list[str] = []
        collected_audio: list[bytes] = []

        try:
            logger.info(f"Generating TTS for: {text[:50]}...")

            # Split text thành sentences
            sentences = split_into_sentences(text)
            logger.info(f"Split result: {sentences}")
            logger.info(f"Split into {len(sentences)} sentences")

            if not sentences:
                sentences = [text]

            # Gửi signal bắt đầu streaming
            await self.websocket_handler.websocket.send_json(
                {
                    "type": "ai_streaming_start",
                    "total_sentences": len(sentences),
                    "timestamp": datetime.now().isoformat(),
                }
            )

            all_audio_bytes = b""

            for i, sentence in enumerate(sentences):
                if not sentence:
                    continue

                logger.info(
                    f"Processing sentence {i+1}/{len(sentences)}: {sentence[:30]}..."
                )

                # 1. Generate TTS cho sentence
                audio_bytes = await get_speech_from_text(sentence)
                logger.info(f"TTS for sentence {i+1} returned {len(audio_bytes)} bytes")
                all_audio_bytes += audio_bytes

                # Collect for return
                collected_sentences.append(sentence)
                collected_audio.append(audio_bytes)

                # 2. Encode audio to base64
                audio_base64 = base64.b64encode(audio_bytes).decode("utf-8")

                # 3. Gửi sentence_chunk với cả text và audio_base64
                await self.websocket_handler.websocket.send_json(
                    {
                        "type": "sentence_chunk",
                        "text": sentence,
                        "audio_base64": audio_base64,
                        "sentence_index": i,
                        "total_sentences": len(sentences),
                        "is_last": (i == len(sentences) - 1),
                        "timestamp": datetime.now().isoformat(),
                    }
                )
                logger.info(f"Sent sentence_chunk {i+1}/{len(sentences)} via WebSocket")

            # Gửi signal kết thúc streaming
            await self.websocket_handler.websocket.send_json(
                {
                    "type": "ai_streaming_end",
                    "total_audio_bytes": len(all_audio_bytes),
                    "timestamp": datetime.now().isoformat(),
                }
            )

            logger.info(
                f"Streaming completed: {len(sentences)} sentences, {len(all_audio_bytes)} total bytes"
            )

            return collected_sentences, collected_audio

        except Exception as e:
            logger.exception(f"TTS streaming error: {e}", exc_info=True)
            raise

    async def _send_text_chunk(self, data: Dict[str, Any]):
        """Override để gửi text qua WebSocket"""
        msg_type = data.get("type")
        if msg_type == "ai_response":
            # Skip sending full text, rely on run_tts_via_ws to stream sentences
            logger.info(
                "Skipping full ai_response text, waiting for TTS streaming sentences"
            )
        elif msg_type == "user_transcript":
            await self.websocket_handler.websocket.send_json(
                {
                    "type": "transcript",
                    "content": data.get("content", ""),
                    "timestamp": data.get("timestamp", datetime.now().isoformat()),
                }
            )
        elif msg_type == "status":
            await self.websocket_handler.websocket.send_json(
                {
                    "type": "status",
                    "content": data.get("content", ""),
                    "timestamp": datetime.now().isoformat(),
                }
            )
        elif msg_type == "not_relevant":
            await self.websocket_handler.websocket.send_json(
                {
                    "type": "not_relevant",
                    "message": data.get("message", ""),
                    "explanation": data.get("explanation", ""),
                    "guidance": data.get("guidance", ""),
                    "timestamp": data.get("timestamp", datetime.now().isoformat()),
                }
            )
        elif msg_type == "suggestion":
            await self.websocket_handler.websocket.send_json(
                {
                    "type": "suggestion",
                    "content": data.get("content", ""),
                    "timestamp": data.get("timestamp", datetime.now().isoformat()),
                }
            )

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

            # Generate TTS and stream audio - capture for storage
            logger.info("Starting TTS generation and streaming...")
            sentences, audio_list = await self.run_tts_and_stream(opening_message)

            # Store in _last_ai_turn for saving when user responds
            self._last_ai_turn = {
                "texts": sentences,
                "audio_bytes": audio_list,
            }
            logger.info(
                f"Stored opening message in _last_ai_turn: {len(sentences)} sentences"
            )

            logger.info("Opening message sent successfully")

        except Exception as e:
            logger.error(f"Error generating opening message: {e}", exc_info=True)

    async def _publish_to_redis_queue(
        self,
        user_audio: Optional[bytes] = None,
        user_text: Optional[str] = None,
        ai_audio: Optional[list[bytes]] = None,
        ai_text: Optional[list[str]] = None,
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
            ai_audio_b64_list = None

            if user_audio:
                user_audio_b64 = base64.b64encode(user_audio).decode("utf-8")
            if ai_audio:
                # List of audio bytes → list of base64 strings
                ai_audio_b64_list = [
                    base64.b64encode(audio).decode("utf-8") for audio in ai_audio
                ]

            # Gửi task vào Celery queue
            task = process_conversation_message.delay(
                session_id=self.session_id,
                user_text=user_text or "",
                ai_text=ai_text or [],
                user_audio_b64=user_audio_b64,
                ai_audio_b64=ai_audio_b64_list,
                timestamp=datetime.now().isoformat(),
            )

            logger.info(f"📤 Sent Celery task {task.id} for session {self.session_id}")
        except Exception as e:
            logger.error(f"Failed to send Celery task: {e}", exc_info=True)

    async def cleanup(self):
        logger.info("ConversationHandler cleaned up")
