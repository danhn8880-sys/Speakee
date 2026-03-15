"""
Conversation Handler - Xử lý flow STT → Multi-Agent → TTS và quản lý chat history
"""

import asyncio
import base64
import re
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi_sqlalchemy import db

from module.database.postgre.repository import session_repository
from module.database.postgre.tables import Scenario
from module.domain.agent.multi_agent import MultiAgentOrchestrator
from module.domain.triton_client import triton_client
from module.utils.log import Logger
from module.worker.tasks import process_conversation_message

from .config import ConversationConfig


class SentenceBuffer:
    """Buffer tokens và yield sentences khi detect punctuation"""

    # Match ellipsis (...) first, then single punctuation marks
    SENTENCE_ENDINGS = re.compile(r"\.{3}|[.!?]")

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
        self.expected_result = self.scenario_data.expected_result or []

        # Multi-Agent Orchestrator
        self.multi_agent = MultiAgentOrchestrator()
        # self.task_completion_agent = TaskCompletionAgent()
        Logger.info("Multi-Agent Orchestrator and TaskCompletionAgent initialized")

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

        # Track completed tasks for this session
        self._completed_tasks: List[str] = []

        Logger.info(
            "ConversationHandler initialized with multi-agent system and task completion"
        )

    async def process_user_audio_webm(self, audio_bytes: bytes):
        """
        Xử lý audio WebM/Opus từ user: STT → Streaming Multi-Agent → TTS (streaming)

        Args:
            audio_bytes: WebM/Opus audio bytes
        """
        if self._processing:
            Logger.warning("Already processing a request, skipping")
            return

        self._processing = True

        try:
            timestamp = datetime.utcnow().isoformat()

            # 1. STT - Gửi WebM/Opus trực tiếp đến STT API
            Logger.info("Running STT with WebM/Opus audio...")
            await self._send_text_chunk({"type": "status", "content": "Listening..."})
            # audio_data, sample_rate = sf.read(io.BytesIO(audio_bytes))
            # audio_int16 = (audio_data * 32767).astype(np.int16)

            # Create WAV file in memory
            # wav_buffer = io.BytesIO()
            # sf.write(wav_buffer, audio_int16, 16000, format="WAV")
            # wav_bytes = wav_buffer.getvalue()

            transcript = await triton_client.get_text_from_audio(audio_bytes)
            Logger.debug(f"Transcript={transcript}")
            if not transcript:
                Logger.info("Empty transcript, skipping")
                await self._send_text_chunk(
                    {
                        "type": "user_transcript",
                        "content": "No speech detected",
                        "timestamp": timestamp,
                    }
                )
                return

            Logger.info(f"Transcript: {transcript}")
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

            # Update session end_time on every user interaction
            asyncio.create_task(self._update_session_end_time())

            # 2. Multi-Agent Streaming - Generate response và TTS song song
            Logger.info("Generating AI response with streaming multi-agent...")
            await self._send_text_chunk({"type": "status", "content": "Thinking..."})

            await self._generate_ai_response_streaming(transcript)

            await self._send_text_chunk({"type": "status", "content": "Ready"})

        except Exception as e:
            Logger.exception(f"Error processing user audio: {e}")
            await self._send_text_chunk(
                {"type": "error", "content": "Hệ thống gặp lỗi, vui lòng thử lại."}
            )
        finally:
            self._processing = False

    async def _generate_ai_response_streaming(
        self, user_message: str, is_opening: bool = False
    ):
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
                    try:
                        idx, sentence = await asyncio.wait_for(
                            sentence_queue.get(), timeout=0.1
                        )
                    except asyncio.TimeoutError:
                        if done_producing.is_set() and sentence_queue.empty():
                            break
                        continue

                    Logger.info(
                        f"TTS Worker processing sentence {idx}: {sentence[:30]}..."
                    )
                    try:
                        audio_bytes = await triton_client.get_speech_from_text(sentence)
                        audio_base64 = base64.b64encode(audio_bytes).decode("utf-8")
                        results[idx] = (sentence, audio_bytes, audio_base64)
                    except Exception as e:
                        Logger.exception(
                            f"TTS Worker Synthesis error for sentence {idx}: {e}"
                        )
                        # Store empty audio to avoid blocking the sender
                        results[idx] = (sentence, b"", "")
                    finally:
                        sentence_queue.task_done()
                except Exception as e:
                    Logger.exception(f"TTS Worker unexpected error: {e}")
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
                    Logger.info(f"Sent sentence_chunk {next_to_send[0]} via WebSocket")
                    next_to_send[0] += 1
                elif done_producing.is_set() and next_to_send[0] >= sentence_index[0]:
                    # All queued sentences have been sent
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

        async def producer():
            async for event in self.multi_agent.process_streaming(
                user_message=user_message,
                scenario_title=self.scenario_title,
                ai_role=self.ai_role,
                user_role=self.user_role,
                extra_info=self.extra_info,
                expected_result=self.expected_result,
                completed_tasks=self._completed_tasks,
                conversation_history=self.conversation_history,
                is_opening=is_opening,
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
                        Logger.info(
                            f"Queued sentence {sentence_index[0]}: {sentence[:30]}..."
                        )
                        sentence_index[0] += 1
                
                elif event_type == "tokens_done":
                    # Tokens stream finished, flush remaining buffer immediately
                    remaining = sentence_buffer.flush()
                    if remaining:
                        await sentence_queue.put((sentence_index[0], remaining))
                        Logger.info(
                            f"Queued final sentence early on tokens_done {sentence_index[0]}: {remaining[:30]}..."
                        )
                        sentence_index[0] += 1
                    
                    # Signal that all sentence producing is done!
                    # This allows TTS workers and sender to finish while suggestion is being generated
                    done_producing.set()

                elif event_type == "suggestion":
                    suggestion_holder[0] = event.get("content", "")
                    Logger.debug(f"Suggestion: {suggestion_holder}")

                elif event_type == "done":
                    # Final safety flush
                    remaining = sentence_buffer.flush()
                    if remaining:
                        await sentence_queue.put((sentence_index[0], remaining))
                        sentence_index[0] += 1
                    
                    # Ensure it's set if not already
                    done_producing.set()

        producer_task = asyncio.create_task(producer())

        # Wait for all TTS workers, sender, and producer to complete
        await asyncio.gather(producer_task, *workers, sender_task)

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

        Logger.info(f"Streaming completed: {sentence_index[0]} sentences")

        # Store this turn's AI data for saving when user responds
        self._last_ai_turn = {
            "texts": collected_sentences,
            "audio_bytes": collected_audio,
        }

        # Check and update task completion (fire-and-forget)
        if self.expected_result and not is_opening:
            asyncio.create_task(self._check_and_update_task_completion())

    async def _send_text_chunk(self, data: Dict[str, Any]):
        """Override để gửi text qua WebSocket"""
        msg_type = data.get("type")
        if msg_type == "ai_response":
            # Skip sending full text, rely on run_tts_via_ws to stream sentences
            Logger.info(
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
        elif msg_type == "error":
            await self.websocket_handler.websocket.send_json(
                {
                    "type": "error",
                    "error": data.get("content", "Unknown error"),
                    "timestamp": datetime.now().isoformat(),
                }
            )

    async def generate_and_send_opening_message(self):
        """
        Generate và gửi câu mở đầu từ AI
        """
        try:
            Logger.info("Generating opening message from AI...")
            await self._send_text_chunk({"type": "status", "content": "Thinking..."})

            await self._generate_ai_response_streaming("", is_opening=True)

            await self._send_text_chunk({"type": "status", "content": "Ready"})

            Logger.info("Opening message sent successfully")

        except Exception as e:
            Logger.exception(f"Error generating opening message: {e}")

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
            Logger.warning("Session ID not set, cannot publish to queue")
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

            Logger.info(f"📤 Sent Celery task {task.id} for session {self.session_id}")
        except Exception as e:
            Logger.exception(f"Failed to send Celery task: {e}")

    async def _update_session_end_time(self):
        """Update session end_time timestamp (fire-and-forget)"""
        if not self.session_id:
            return
        try:
            from fastapi_sqlalchemy import db

            from module.database.postgre.repository import session_repository

            # Need to create db context since we're outside request scope
            with db():
                session_repository.update_end_time(self.session_id)
            Logger.debug(f"Updated end_time for session {self.session_id}")
        except Exception as e:
            Logger.error(f"Failed to update session end_time: {e}")

    async def _check_and_update_task_completion(self):
        """
        Kiểm tra xem user đã hoàn thành task nào mới và cập nhật DB.
        Gửi WebSocket event nếu có task mới completed.
        """
        if not self.session_id or not self.expected_result:
            return

        try:
            # Get current completed tasks from DB
            with db():
                current_completed = session_repository.get_completed_tasks(
                    self.session_id
                )

            # Update local cache
            self._completed_tasks = current_completed

            # Call TaskCompletionAgent to check for newly completed tasks
            result = await self.multi_agent.task_completion_agent.check_completion(
                conversation_history=self.conversation_history,
                expected_result=self.expected_result,
                completed_tasks=self._completed_tasks,
                scenario_title=self.scenario_title,
                user_role=self.user_role,
                ai_role=self.ai_role,
            )

            if result.newly_completed_tasks:
                Logger.info(
                    f"[TaskCompletion] New tasks completed: {result.newly_completed_tasks}"
                )

                # Update DB with new completed tasks
                with db():
                    session_repository.add_completed_tasks(
                        self.session_id, result.newly_completed_tasks
                    )

                # Update local cache
                self._completed_tasks.extend(result.newly_completed_tasks)

                # Send WebSocket event
                await self.websocket_handler.websocket.send_json(
                    {
                        "type": "task_completed",
                        "newly_completed_tasks": result.newly_completed_tasks,
                        "all_completed_tasks": self._completed_tasks,
                        "total_tasks": len(self.expected_result),
                        "explanation": result.explanation,
                        "timestamp": datetime.now().isoformat(),
                    }
                )

                Logger.info(
                    f"[TaskCompletion] Progress: {len(self._completed_tasks)}/{len(self.expected_result)} tasks"
                )

        except Exception as e:
            Logger.error(
                f"[TaskCompletion] Failed to check/update task completion: {e}"
            )

    async def cleanup(self):
        Logger.info("ConversationHandler cleaned up")
