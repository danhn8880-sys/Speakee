"""
WebSocket Conversation Controller - Xử lý conversation qua WebSocket (không dùng WebRTC)
"""

import asyncio
import json
from datetime import datetime
from typing import Any, Dict

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi_sqlalchemy import db

from api.conversation import ConversationConfig, ConversationHandler
from module.database.postgre.repository import scenario_repository, session_repository
from module.database.postgre.tables import Session as DBSession
from module.database.redis_client import redis_client
from module.domain.tts.inference import get_speech_from_text
from module.utils.log import setup_logger

logger = setup_logger(__name__)
router = APIRouter()

# Store active conversations: session_id -> ConversationHandler
# (Giữ in-memory vì ConversationHandler không serialize được)
active_conversations: Dict[str, ConversationHandler] = {}

# Store WebSocket connections: session_id -> WebSocket
# (Giữ in-memory vì WebSocket objects không serialize được)
active_websockets: Dict[str, WebSocket] = {}

# conversation_started đã chuyển sang Redis
# Sử dụng: await redis_client.get_conversation_started(session_id)
# và: await redis_client.set_conversation_started(session_id, True)


class WebSocketConversationHandler:
    """Wrapper để gửi audio và text qua WebSocket"""

    def __init__(self, websocket: WebSocket):
        self.websocket = websocket
        self.config = (
            ConversationConfig()
        )  # Use ConversationConfig for audio parameters

    async def send_text(
        self, text: str, msg_type: str = "ai_response", timestamp: str = None
    ):
        """Gửi text qua WebSocket"""
        await self.websocket.send_json(
            {
                "type": msg_type,
                "content": text,
                "timestamp": timestamp or datetime.now().isoformat(),
            }
        )

    async def send_audio(self, audio_bytes: bytes):
        """
        Gửi audio qua WebSocket binary

        Args:
            audio_bytes: WAV audio bytes
        """
        # Gửi metadata trước
        await self.websocket.send_json(
            {
                "type": "audio_start",
                "format": "wav",
                "sample_rate": 16000,
                "size": len(audio_bytes),
            }
        )

        # Gửi audio chunks (8KB mỗi chunk)
        chunk_size = 8192
        for i in range(0, len(audio_bytes), chunk_size):
            chunk = audio_bytes[i : i + chunk_size]
            await self.websocket.send_bytes(chunk)

        # Gửi signal kết thúc
        await self.websocket.send_json({"type": "audio_end"})


@router.websocket("/ws/conversation/{session_id}")
async def websocket_conversation(websocket: WebSocket, session_id: int):
    """
    WebSocket endpoint cho conversation - Đơn giản hơn WebRTC

    Flow:
    1. FE → WS: Connect với session_id
    2. WS → FE: {"type": "connected"}
    3. FE → WS: {"type": "start_conversation"}
    4. WS → FE: {"type": "ai_response", "content": "...", "timestamp": "..."}
    5. WS → FE: {"type": "audio_start", ...} + Binary audio chunks + {"type": "audio_end"}
    6. FE → WS: Binary audio chunks (user speech)
    7. WS → FE: {"type": "transcript", "content": "..."} (STT result)
    """
    await websocket.accept()
    session_id_str = str(session_id)
    logger.info(f"WebSocket conversation connection accepted for session {session_id}")

    try:
        # Lấy cả scenario và session trong 1 query để tránh 2 lần query DB
        scenario_data, db_session = (
            scenario_repository.get_scenario_and_session_by_session_id(session_id)
        )

        if not scenario_data:
            await websocket.send_json(
                {
                    "type": "error",
                    "error": f"Scenario not found for session {session_id}",
                }
            )
            return

        if not db_session:
            await websocket.send_json(
                {"type": "error", "error": f"Session {session_id} not found"}
            )
            return

        # Tạo ConversationHandler
        config = ConversationConfig()
        conversation_handler = ConversationHandler(
            config,
            session_id=session_id,
            initial_chat_history=[],
            scenario_data=scenario_data,
        )

        # Tạo WebSocket wrapper
        ws_handler = WebSocketConversationHandler(websocket)

        # Set WebSocket handler cho ConversationHandler
        conversation_handler.set_websocket_handler(ws_handler)

        # Override conversation handler methods để gửi qua WebSocket
        original_send_text = conversation_handler._send_text_chunk
        original_run_tts = conversation_handler._run_tts_and_stream

        async def send_text_via_ws(data: Dict[str, Any]):
            """Override để gửi text qua WebSocket"""
            msg_type = data.get("type")
            if msg_type == "ai_response":
                # Skip sending full text, rely on run_tts_via_ws to stream sentences
                logger.info(
                    "Skipping full ai_response text, waiting for TTS streaming sentences"
                )
            elif msg_type == "user_transcript":
                await websocket.send_json(
                    {
                        "type": "transcript",
                        "content": data.get("content", ""),
                        "timestamp": data.get("timestamp", datetime.now().isoformat()),
                    }
                )
            elif msg_type == "status":
                await websocket.send_json(
                    {
                        "type": "status",
                        "content": data.get("content", ""),
                        "timestamp": datetime.now().isoformat(),
                    }
                )
            elif msg_type == "not_relevant":
                await websocket.send_json(
                    {
                        "type": "not_relevant",
                        "message": data.get("message", ""),
                        "explanation": data.get("explanation", ""),
                        "guidance": data.get("guidance", ""),
                        "timestamp": data.get("timestamp", datetime.now().isoformat()),
                    }
                )
            elif msg_type == "suggestion":
                await websocket.send_json(
                    {
                        "type": "suggestion",
                        "content": data.get("content", ""),
                        "timestamp": data.get("timestamp", datetime.now().isoformat()),
                    }
                )

        async def run_tts_via_ws(text: str):
            """
            Override để gửi audio qua WebSocket - STREAMING TỪNG CÂU

            Flow mới (BE gửi text + audio cùng lúc):
            1. Split text thành sentences
            2. Với mỗi sentence:
               a. Gọi TTS cho sentence đó
               b. Gửi sentence_chunk với text + audio_base64 → FE
            3. FE nhận và bỏ vào queue để phát lần lượt
            """
            import base64
            import re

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

            try:
                logger.info(f"Generating TTS for: {text[:50]}...")

                # Split text thành sentences
                sentences = split_into_sentences(text)
                logger.info(f"Split result: {sentences}")
                logger.info(f"Split into {len(sentences)} sentences")

                if not sentences:
                    sentences = [text]

                # Gửi signal bắt đầu streaming
                await websocket.send_json(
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
                    logger.info(
                        f"TTS for sentence {i+1} returned {len(audio_bytes)} bytes"
                    )
                    all_audio_bytes += audio_bytes

                    # 2. Encode audio to base64
                    audio_base64 = base64.b64encode(audio_bytes).decode("utf-8")

                    # 3. Gửi sentence_chunk với cả text và audio_base64
                    await websocket.send_json(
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
                    logger.info(
                        f"Sent sentence_chunk {i+1}/{len(sentences)} via WebSocket"
                    )

                # Gửi signal kết thúc streaming
                await websocket.send_json(
                    {
                        "type": "ai_streaming_end",
                        "total_audio_bytes": len(all_audio_bytes),
                        "timestamp": datetime.now().isoformat(),
                    }
                )

                logger.info(
                    f"Streaming completed: {len(sentences)} sentences, {len(all_audio_bytes)} total bytes"
                )

            except Exception as e:
                logger.exception(f"TTS streaming error: {e}", exc_info=True)
                raise

        # Override methods
        conversation_handler._send_text_chunk = send_text_via_ws
        conversation_handler._run_tts_and_stream = run_tts_via_ws

        # Store handlers (in-memory)
        active_conversations[session_id_str] = conversation_handler
        active_websockets[session_id_str] = websocket

        # Cache session state trong Redis
        try:
            await redis_client.set_session_active(
                session_id=session_id,
                scenario_id=scenario_data.id if scenario_data else None,
                user_id=db_session.user_id if db_session else None,
                websocket_connected=True,
            )
        except Exception as e:
            logger.warning(f"Failed to cache session in Redis: {e}")

        # Send connected message
        await websocket.send_json(
            {
                "type": "connected",
                "message": "WebSocket conversation connected",
                "session_id": session_id,
            }
        )

        # Message loop
        audio_buffer = bytearray()
        is_receiving_audio = False

        while True:
            try:
                # Receive message (text or binary)
                message = await websocket.receive()

                if "text" in message:
                    # Text message
                    data = json.loads(message["text"])
                    msg_type = data.get("type")
                    logger.info(f"Received message type: {msg_type}")

                    if msg_type == "start_conversation":
                        # Prevent duplicate start_conversation calls (check Redis)
                        already_started = False
                        try:
                            already_started = (
                                await redis_client.get_conversation_started(session_id)
                            )
                        except Exception as e:
                            logger.warning(
                                f"Failed to check conversation_started in Redis: {e}"
                            )

                        if already_started:
                            logger.warning(
                                f"Conversation already started for session {session_id_str}, ignoring duplicate start_conversation"
                            )
                            await websocket.send_json(
                                {
                                    "type": "start_conversation_ack",
                                    "session_id": session_id,
                                }
                            )
                            continue

                        # Mark conversation as started (in Redis)
                        try:
                            await redis_client.set_conversation_started(
                                session_id, True
                            )
                        except Exception as e:
                            logger.warning(
                                f"Failed to set conversation_started in Redis: {e}"
                            )

                        # Generate và gửi opening message
                        logger.info("Starting conversation...")
                        try:
                            opening_message = await conversation_handler.roleplay_agent.generate_opening_message(
                                scenario_title=conversation_handler.scenario_title,
                                ai_role=conversation_handler.ai_role,
                                user_role=conversation_handler.user_role,
                                extra_info=conversation_handler.extra_info,
                            )

                            # Update conversation history
                            conversation_handler.conversation_history.append(
                                {"role": "ai", "content": opening_message}
                            )

                            # Send text - REMOVED to avoid duplicate
                            # await ws_handler.send_text(opening_message)

                            # Generate và gửi audio
                            await run_tts_via_ws(opening_message)

                            # Send acknowledgment
                            await websocket.send_json(
                                {
                                    "type": "start_conversation_ack",
                                    "session_id": session_id,
                                }
                            )

                            logger.info("Opening message sent successfully")

                        except Exception as e:
                            logger.exception(
                                f"Error generating opening message: {e}", exc_info=True
                            )
                            await websocket.send_json(
                                {
                                    "type": "error",
                                    "error": f"Failed to start conversation: {str(e)}",
                                }
                            )

                    elif msg_type == "audio_start":
                        # Bắt đầu nhận audio từ user
                        logger.info(
                            f"Received audio_start for session {session_id_str}"
                        )
                        audio_buffer = bytearray()
                        is_receiving_audio = True
                        logger.info("Started receiving user audio")

                    elif msg_type == "audio_end":
                        # Kết thúc nhận audio, xử lý STT
                        logger.info(f"Received audio_end for session {session_id_str}")
                        logger.info(
                            f"Audio buffer state: is_receiving_audio={is_receiving_audio}, buffer_size={len(audio_buffer)}"
                        )
                        if is_receiving_audio and len(audio_buffer) > 0:
                            try:
                                logger.info(
                                    f"Processing user audio: {len(audio_buffer)} bytes (WebM/Opus format)"
                                )
                                # Frontend gửi WebM/Opus, gửi trực tiếp đến STT API
                                # STT API sẽ decode WebM/Opus thành text
                                audio_bytes = bytes(audio_buffer)
                                # Process với conversation handler (sẽ gửi WebM bytes đến STT API)
                                asyncio.create_task(
                                    conversation_handler.process_user_audio_webm(
                                        audio_bytes
                                    )
                                )
                                logger.info(
                                    "Created task to process user speech (WebM)"
                                )
                            except Exception as e:
                                logger.exception(
                                    f"Error processing user audio: {e}", exc_info=True
                                )
                        else:
                            logger.warning(
                                f"Audio buffer is empty or not receiving. is_receiving_audio={is_receiving_audio}, buffer_size={len(audio_buffer)}"
                            )
                        audio_buffer = bytearray()
                        is_receiving_audio = False

                    elif msg_type == "stop_recording":
                        # Kết thúc nhận audio, xử lý STT (backward compatibility)
                        logger.info(
                            f"Received stop_recording for session {session_id_str}"
                        )
                        if is_receiving_audio and len(audio_buffer) > 0:
                            try:
                                logger.info(
                                    f"Processing user audio: {len(audio_buffer)} bytes (WebM/Opus format)"
                                )
                                # Frontend gửi WebM/Opus, gửi trực tiếp đến STT API
                                audio_bytes = bytes(audio_buffer)
                                # Process với conversation handler (sẽ gửi WebM bytes đến STT API)
                                asyncio.create_task(
                                    conversation_handler.process_user_audio_webm(
                                        audio_bytes
                                    )
                                )
                                logger.info(
                                    "Created task to process user speech (WebM)"
                                )
                            except Exception as e:
                                logger.exception(
                                    f"Error processing user audio: {e}", exc_info=True
                                )
                        audio_buffer = bytearray()
                        is_receiving_audio = False

                    elif msg_type == "cancel_recording":
                        logger.info(
                            f"Received cancel_recording for session {session_id_str}"
                        )
                        audio_buffer = bytearray()
                        is_receiving_audio = False

                    elif msg_type == "ping":
                        # Keep-alive
                        await websocket.send_json({"type": "pong"})

                elif "bytes" in message:
                    # Binary message = audio chunk từ user
                    if not is_receiving_audio:
                        # This is the start of audio stream (nếu chưa nhận audio_start message)
                        is_receiving_audio = True
                        audio_buffer = bytearray()
                        logger.info(
                            "Started receiving audio stream from client (no audio_start message)"
                        )

                    audio_buffer.extend(message["bytes"])
                    logger.debug(
                        f"Received audio chunk: {len(message['bytes'])} bytes, total: {len(audio_buffer)}"
                    )

            except WebSocketDisconnect:
                logger.info(f"WebSocket disconnected for session {session_id}")
                break
            except RuntimeError as e:
                # Handle "Cannot call receive once disconnect message has been received"
                if "disconnect" in str(e).lower() or "receive" in str(e).lower():
                    logger.info(
                        f"WebSocket already disconnected for session {session_id}: {e}"
                    )
                    break
                else:
                    logger.exception(
                        f"Runtime error in WebSocket conversation: {e}", exc_info=True
                    )
                    # Don't break on other runtime errors, continue loop
            except Exception as e:
                logger.exception(f"Error in WebSocket conversation: {e}", exc_info=True)
                # Try to send error, but don't fail if connection is closed
                try:
                    await websocket.send_json({"type": "error", "error": str(e)})
                except (WebSocketDisconnect, RuntimeError) as send_error:
                    # Connection already closed, break loop
                    logger.info(f"Connection closed while sending error: {send_error}")
                    break
                except:
                    # Other errors when sending, continue loop
                    pass

    except Exception as e:
        logger.exception(f"Error setting up WebSocket conversation: {e}", exc_info=True)
    finally:
        # Cleanup in-memory
        if session_id_str in active_conversations:
            del active_conversations[session_id_str]
        if session_id_str in active_websockets:
            del active_websockets[session_id_str]

        # Cleanup Redis
        try:
            await redis_client.delete_session_state(session_id)
        except Exception as e:
            logger.warning(f"Failed to cleanup session in Redis: {e}")

        logger.info(f"Cleaned up conversation for session {session_id}")
