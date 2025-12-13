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
from module.database.redis_client import redis_client
from module.utils.log import setup_logger
from api.controller.message_type import MessageType

logger = setup_logger(__name__)
router = APIRouter()


active_conversations: Dict[str, ConversationHandler] = {}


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
        ws_handler = WebSocketConversationHandler(websocket)
        conversation_handler = ConversationHandler(
            config,
            session_id=session_id,
            initial_chat_history=[],
            scenario_data=scenario_data,
            websocket_handler=ws_handler,
        )

        # Store handlers (in-memory)
        active_conversations[session_id_str] = conversation_handler

        await redis_client.set_session_active(
            session_id=session_id,
            scenario_id=scenario_data.id if scenario_data else None,
            user_id=db_session.user_id if db_session else None,
            websocket_connected=True,
        )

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

        # Biến để check người dùng đang ghi âm
        is_receiving_audio = False

        while True:
            try:
                # Receive message (text or binary)
                message = await websocket.receive()

                if "text" in message:
                    # Text message
                    data = json.loads(message["text"])
                    msg_type = MessageType(data.get("type"))
                    logger.info(f"Received message type: {msg_type}")

                    if msg_type == MessageType.START_CONVERSATION:
                        # Prevent duplicate start_conversation calls (check Redis)
                        already_started = await redis_client.get_conversation_started(
                            session_id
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
                        await redis_client.set_conversation_started(session_id, True)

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

                            # Generate và gửi audio, capture for storage
                            sentences, audio_list = (
                                await conversation_handler.run_tts_and_stream(
                                    opening_message
                                )
                            )

                            # Store in _last_ai_turn for saving when user responds
                            conversation_handler._last_ai_turn = {
                                "texts": sentences,
                                "audio_bytes": audio_list,
                            }

                            # Send acknowledgment
                            await websocket.send_json(
                                {
                                    "type": "start_conversation_ack",
                                    "session_id": session_id,
                                }
                            )

                            logger.info(
                                f"Opening message sent successfully, stored {len(sentences)} sentences in _last_ai_turn"
                            )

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

                    elif msg_type == MessageType.AUDIO_START:
                        # Bắt đầu nhận audio từ user
                        logger.info(
                            f"Received audio_start for session {session_id_str}"
                        )
                        audio_buffer = bytearray()
                        is_receiving_audio = True
                        logger.info("Started receiving user audio")

                    elif msg_type == MessageType.AUDIO_END:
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

                    elif msg_type == MessageType.CANCEL_RECORDING:
                        logger.info(
                            f"Received cancel_recording for session {session_id_str}"
                        )
                        audio_buffer = bytearray()
                        is_receiving_audio = False

                    elif msg_type == MessageType.PING:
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
                except Exception as e:
                    # Other errors when sending, continue loop
                    logger.exception(f"Error sending error: {e}", exc_info=True)

    except Exception as e:
        logger.exception(f"Error setting up WebSocket conversation: {e}", exc_info=True)
    finally:
        # Cleanup in-memory
        if session_id_str in active_conversations:
            del active_conversations[session_id_str]

        # Cleanup Redis
        await redis_client.delete_session_state(session_id)

        logger.info(f"Cleaned up conversation for session {session_id}")
