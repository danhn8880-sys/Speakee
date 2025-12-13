"""
Enum cho các loại message trong WebSocket conversation
"""

from enum import Enum


class MessageType(str, Enum):
    """
    Enum định nghĩa tất cả các loại message có thể được gửi/nhận qua WebSocket
    trong conversation flow.

    Kế thừa từ str để có thể so sánh trực tiếp với string và serialize dễ dàng.
    """

    # ========== MESSAGES TỪ CLIENT → SERVER ==========

    START_CONVERSATION = "start_conversation"
    """
    Client gửi để bắt đầu cuộc hội thoại.
    
    Flow:
    1. Client kết nối WebSocket
    2. Client gửi message type này
    3. Server generate opening message từ AI
    4. Server gửi lại ai_response và audio
    
    Xử lý:
    - Kiểm tra xem conversation đã được start chưa (qua Redis)
    - Generate opening message từ roleplay agent
    - Chạy TTS và stream audio về client
    - Gửi start_conversation_ack để xác nhận
    """

    AUDIO_START = "audio_start"
    """
    Client gửi để báo hiệu bắt đầu gửi audio chunks.
    
    Flow:
    1. User bắt đầu ghi âm trên frontend
    2. Client gửi message này
    3. Server khởi tạo audio buffer
    4. Server set flag is_receiving_audio = True
    
    Xử lý:
    - Reset audio_buffer = bytearray()
    - Set is_receiving_audio = True
    - Chuẩn bị nhận binary audio chunks
    """

    AUDIO_END = "audio_end"
    """
    Client gửi để báo hiệu kết thúc gửi audio chunks.
    
    Flow:
    1. User dừng ghi âm trên frontend
    2. Client gửi message này
    3. Server xử lý audio buffer (STT)
    4. Server gửi transcript về client
    5. Server generate AI response
    
    Xử lý:
    - Kiểm tra audio_buffer có dữ liệu không
    - Gửi audio (WebM/Opus format) đến STT API
    - Process user audio qua conversation_handler.process_user_audio_webm()
    - Reset buffer và flag is_receiving_audio = False
    """

    CANCEL_RECORDING = "cancel_recording"
    """
    Client gửi để hủy recording hiện tại.
    
    Flow:
    1. User click cancel recording trên frontend
    2. Client gửi message này
    3. Server xóa audio buffer mà không xử lý
    
    Xử lý:
    - Reset audio_buffer = bytearray()
    - Set is_receiving_audio = False
    - KHÔNG xử lý STT (khác với AUDIO_END)
    """

    PING = "ping"
    """
    Client gửi để keep-alive WebSocket connection.
    
    Flow:
    1. Client gửi ping định kỳ (heartbeat)
    2. Server respond với PONG
    
    Xử lý:
    - Gửi lại message type PONG
    - Giữ connection alive
    """

    # ========== MESSAGES TỪ SERVER → CLIENT ==========

    CONNECTED = "connected"
    """
    Server gửi khi WebSocket connection được thiết lập thành công.
    
    Payload:
    {
        "type": "connected",
        "message": "WebSocket conversation connected",
        "session_id": <session_id>
    }
    
    Flow:
    1. Client connect WebSocket
    2. Server accept connection
    3. Server load scenario và session từ DB
    4. Server gửi message này để confirm
    """

    AI_RESPONSE = "ai_response"
    """
    Server gửi text response từ AI.
    
    Payload:
    {
        "type": "ai_response",
        "content": "<AI text response>",
        "timestamp": "<ISO datetime>"
    }
    
    Flow:
    - AI generate response text
    - Server gửi text này về client
    - Client hiển thị trong chat UI
    - Thường đi kèm với audio (TTS)
    """

    AUDIO_START_RESPONSE = "audio_start"
    """
    Server gửi metadata trước khi gửi audio chunks.
    
    Payload:
    {
        "type": "audio_start",
        "format": "wav",
        "sample_rate": 16000,
        "size": <total_bytes>
    }
    
    Flow:
    1. Server generate audio từ TTS
    2. Server gửi metadata này
    3. Server gửi binary audio chunks
    4. Server gửi AUDIO_END_RESPONSE
    """

    AUDIO_END_RESPONSE = "audio_end"
    """
    Server gửi để báo hiệu kết thúc gửi audio chunks.
    
    Payload:
    {
        "type": "audio_end"
    }
    
    Flow:
    - Sau khi gửi hết audio chunks
    - Client biết audio đã complete
    - Client có thể play audio
    """

    TRANSCRIPT = "transcript"
    """
    Server gửi kết quả STT (Speech-to-Text) từ user audio.
    
    Payload:
    {
        "type": "transcript",
        "content": "<transcribed text>"
    }
    
    Flow:
    1. Server nhận audio từ client
    2. Server gửi đến STT API
    3. Server nhận transcript
    4. Server gửi message này về client
    5. Client hiển thị transcript trong chat
    """

    START_CONVERSATION_ACK = "start_conversation_ack"
    """
    Server gửi để acknowledge START_CONVERSATION request.
    
    Payload:
    {
        "type": "start_conversation_ack",
        "session_id": <session_id>
    }
    
    Flow:
    - Sau khi xử lý START_CONVERSATION thành công
    - Confirm rằng conversation đã được khởi tạo
    """

    PONG = "pong"
    """
    Server response cho PING message.
    
    Payload:
    {
        "type": "pong"
    }
    
    Flow:
    - Client gửi PING
    - Server respond PONG
    - Keep connection alive
    """

    ERROR = "error"
    """
    Server gửi khi có lỗi xảy ra.
    
    Payload:
    {
        "type": "error",
        "error": "<error message>"
    }
    
    Các trường hợp:
    - Scenario không tồn tại
    - Session không tồn tại
    - Lỗi khi generate opening message
    - Lỗi khi xử lý audio
    - Lỗi trong quá trình conversation
    """


# ========== HELPER FUNCTIONS ==========


def is_client_message(msg_type: str) -> bool:
    """
    Kiểm tra xem message type có phải từ client không.

    Args:
        msg_type: Message type string

    Returns:
        True nếu là message từ client → server
    """
    client_messages = {
        MessageType.START_CONVERSATION,
        MessageType.AUDIO_START,
        MessageType.AUDIO_END,
        MessageType.CANCEL_RECORDING,
        MessageType.PING,
    }
    return msg_type in client_messages


def is_server_message(msg_type: str) -> bool:
    """
    Kiểm tra xem message type có phải từ server không.

    Args:
        msg_type: Message type string

    Returns:
        True nếu là message từ server → client
    """
    server_messages = {
        MessageType.CONNECTED,
        MessageType.AI_RESPONSE,
        MessageType.AUDIO_START_RESPONSE,
        MessageType.AUDIO_END_RESPONSE,
        MessageType.TRANSCRIPT,
        MessageType.START_CONVERSATION_ACK,
        MessageType.PONG,
        MessageType.ERROR,
    }
    return msg_type in server_messages
