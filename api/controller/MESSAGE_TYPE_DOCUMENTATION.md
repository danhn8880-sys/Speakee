# WebSocket Message Types Documentation

## Tổng quan

File này mô tả chi tiết tất cả các loại message được sử dụng trong WebSocket conversation flow giữa client (frontend) và server (backend).

## Phân loại Messages

### 📤 Messages từ Client → Server

| Message Type | Mục đích | Khi nào gửi |
|-------------|----------|-------------|
| `start_conversation` | Bắt đầu cuộc hội thoại | Sau khi connect WebSocket thành công |
| `audio_start` | Báo hiệu bắt đầu gửi audio | Khi user bắt đầu ghi âm |
| `audio_end` | Báo hiệu kết thúc gửi audio | Khi user dừng ghi âm |
| `stop_recording` | Dừng recording (legacy) | Backward compatibility với code cũ |
| `cancel_recording` | Hủy recording | Khi user click cancel |
| `ping` | Keep-alive connection | Định kỳ (heartbeat) |

### 📥 Messages từ Server → Client

| Message Type | Mục đích | Khi nào gửi |
|-------------|----------|-------------|
| `connected` | Xác nhận kết nối thành công | Ngay sau khi accept WebSocket |
| `ai_response` | Text response từ AI | Sau khi AI generate response |
| `audio_start` | Metadata trước khi gửi audio | Trước khi stream audio chunks |
| `audio_end` | Kết thúc gửi audio | Sau khi gửi hết audio chunks |
| `transcript` | Kết quả STT | Sau khi xử lý user audio |
| `start_conversation_ack` | Acknowledge start conversation | Sau khi xử lý start_conversation |
| `pong` | Response cho ping | Khi nhận được ping |
| `error` | Thông báo lỗi | Khi có lỗi xảy ra |

## Chi tiết từng Message Type

### 1. `start_conversation` (Client → Server)

**Mục đích:** Khởi tạo cuộc hội thoại và nhận opening message từ AI.

**Payload gửi:**
```json
{
  "type": "start_conversation"
}
```

**Flow xử lý:**
```
1. Client gửi start_conversation
2. Server kiểm tra Redis xem đã start chưa
3. Nếu chưa:
   - Mark conversation as started trong Redis
   - Generate opening message từ roleplay agent
   - Update conversation history
   - Run TTS và stream audio về client
   - Gửi start_conversation_ack
4. Nếu đã start:
   - Log warning
   - Gửi start_conversation_ack (ignore duplicate)
```

**Response nhận được:**
- `ai_response` với opening message
- `audio_start` → audio chunks → `audio_end`
- `start_conversation_ack`

**Lưu ý:**
- Chỉ gọi 1 lần duy nhất khi bắt đầu conversation
- Server có cơ chế prevent duplicate calls

---

### 2. `audio_start` (Client → Server)

**Mục đích:** Báo hiệu client sắp gửi audio chunks.

**Payload gửi:**
```json
{
  "type": "audio_start"
}
```

**Flow xử lý:**
```
1. Client gửi audio_start
2. Server reset audio_buffer = bytearray()
3. Server set is_receiving_audio = True
4. Server sẵn sàng nhận binary audio chunks
```

**Sau đó:**
- Client gửi binary audio chunks (WebM/Opus format)
- Server append vào audio_buffer
- Client gửi `audio_end` khi xong

**Lưu ý:**
- Message này là optional
- Nếu không gửi, server tự detect khi nhận binary data đầu tiên

---

### 3. `audio_end` (Client → Server)

**Mục đích:** Báo hiệu đã gửi xong audio, yêu cầu server xử lý STT.

**Payload gửi:**
```json
{
  "type": "audio_end"
}
```

**Flow xử lý:**
```
1. Client gửi audio_end
2. Server kiểm tra:
   - is_receiving_audio == True?
   - len(audio_buffer) > 0?
3. Nếu OK:
   - Convert buffer thành bytes
   - Gửi đến STT API (WebM format)
   - Process user audio qua conversation_handler
   - Generate AI response
4. Reset buffer và flag
```

**Response nhận được:**
- `transcript` với kết quả STT
- `ai_response` với AI response
- `audio_start` → audio chunks → `audio_end` (AI audio)

**Lưu ý:**
- Audio format: WebM/Opus (frontend gửi)
- Server không convert, gửi trực tiếp đến STT API

---

### 4. `stop_recording` (Client → Server) - LEGACY

**Mục đích:** Backward compatibility với code cũ.

**Khuyến nghị:** Sử dụng `audio_end` thay thế.

**Xử lý:** Giống hệt `audio_end`.

---

### 5. `cancel_recording` (Client → Server)

**Mục đích:** Hủy recording hiện tại mà không xử lý.

**Payload gửi:**
```json
{
  "type": "cancel_recording"
}
```

**Flow xử lý:**
```
1. Client gửi cancel_recording
2. Server reset audio_buffer = bytearray()
3. Server set is_receiving_audio = False
4. KHÔNG xử lý STT
5. KHÔNG generate AI response
```

**Khác biệt với `audio_end`:**
- `audio_end`: Xử lý STT và generate response
- `cancel_recording`: Chỉ reset buffer, không xử lý gì

---

### 6. `ping` (Client → Server)

**Mục đích:** Keep-alive WebSocket connection.

**Payload gửi:**
```json
{
  "type": "ping"
}
```

**Response nhận được:**
```json
{
  "type": "pong"
}
```

**Khuyến nghị:**
- Gửi mỗi 30-60 giây
- Prevent connection timeout

---

### 7. `connected` (Server → Client)

**Mục đích:** Xác nhận WebSocket connection thành công.

**Payload nhận được:**
```json
{
  "type": "connected",
  "message": "WebSocket conversation connected",
  "session_id": 123
}
```

**Khi nào nhận:**
- Ngay sau khi client connect WebSocket
- Sau khi server load scenario và session từ DB

**Action tiếp theo:**
- Client gửi `start_conversation` để bắt đầu

---

### 8. `ai_response` (Server → Client)

**Mục đích:** Gửi text response từ AI.

**Payload nhận được:**
```json
{
  "type": "ai_response",
  "content": "Hello! How can I help you today?",
  "timestamp": "2025-12-11T23:57:55+07:00"
}
```

**Khi nào nhận:**
- Sau `start_conversation` (opening message)
- Sau khi user gửi audio và AI generate response

**Thường đi kèm:**
- `audio_start` → audio chunks → `audio_end` (TTS audio)

---

### 9. `audio_start` (Server → Client)

**Mục đích:** Gửi metadata trước khi stream audio.

**Payload nhận được:**
```json
{
  "type": "audio_start",
  "format": "wav",
  "sample_rate": 16000,
  "size": 245760
}
```

**Sau đó:**
- Server gửi binary audio chunks (8KB mỗi chunk)
- Client nhận và buffer
- Server gửi `audio_end` khi xong

---

### 10. `audio_end` (Server → Client)

**Mục đích:** Báo hiệu đã gửi xong audio.

**Payload nhận được:**
```json
{
  "type": "audio_end"
}
```

**Action:**
- Client biết audio đã complete
- Client có thể play audio từ buffer

---

### 11. `transcript` (Server → Client)

**Mục đích:** Gửi kết quả STT từ user audio.

**Payload nhận được:**
```json
{
  "type": "transcript",
  "content": "I would like to order a coffee"
}
```

**Khi nào nhận:**
- Sau khi server xử lý user audio
- Trước khi nhận `ai_response`

**Action:**
- Client hiển thị transcript trong chat UI
- Client chờ AI response

---

### 12. `start_conversation_ack` (Server → Client)

**Mục đích:** Acknowledge `start_conversation` request.

**Payload nhận được:**
```json
{
  "type": "start_conversation_ack",
  "session_id": 123
}
```

**Khi nào nhận:**
- Sau khi server xử lý `start_conversation` thành công
- Hoặc khi detect duplicate `start_conversation`

---

### 13. `pong` (Server → Client)

**Mục đích:** Response cho `ping`.

**Payload nhận được:**
```json
{
  "type": "pong"
}
```

---

### 14. `error` (Server → Client)

**Mục đích:** Thông báo lỗi.

**Payload nhận được:**
```json
{
  "type": "error",
  "error": "Scenario not found for session 123"
}
```

**Các trường hợp:**
- Scenario không tồn tại
- Session không tồn tại
- Lỗi khi generate opening message
- Lỗi khi xử lý audio
- Lỗi trong quá trình conversation

**Action:**
- Client hiển thị error message
- Client có thể close connection hoặc retry

---

## Complete Conversation Flow

### Flow 1: Khởi tạo Conversation

```
Client                          Server
  |                               |
  |--- WebSocket Connect -------->|
  |                               |
  |<-------- connected -----------|
  |                               |
  |--- start_conversation ------->|
  |                               | (Generate opening message)
  |<------ ai_response -----------|
  |<------ audio_start -----------|
  |<------ binary chunks ---------|
  |<------ audio_end -------------|
  |<-- start_conversation_ack ---|
```

### Flow 2: User gửi Audio

```
Client                          Server
  |                               |
  |--- audio_start -------------->|
  |--- binary chunks ------------>|
  |--- binary chunks ------------>|
  |--- audio_end ---------------->|
  |                               | (STT processing)
  |<------ transcript ------------|
  |                               | (AI generate response)
  |<------ ai_response -----------|
  |<------ audio_start -----------|
  |<------ binary chunks ---------|
  |<------ audio_end -------------|
```

### Flow 3: Keep-alive

```
Client                          Server
  |                               |
  |--- ping --------------------->|
  |<------ pong -----------------|
  |                               |
  (30-60s later)
  |                               |
  |--- ping --------------------->|
  |<------ pong -----------------|
```

---

## Cách sử dụng Enum trong Code

### Import

```python
from api.controller.message_type import MessageType, is_client_message, is_server_message
```

### So sánh Message Type

```python
# Cách 1: So sánh trực tiếp (vì kế thừa str)
if msg_type == MessageType.START_CONVERSATION:
    # Handle start conversation
    pass

# Cách 2: Sử dụng .value
if msg_type == MessageType.START_CONVERSATION.value:
    # Handle start conversation
    pass

# Cách 3: Kiểm tra loại message
if is_client_message(msg_type):
    # Handle client message
    pass
```

### Gửi Message

```python
# Server → Client
await websocket.send_json({
    "type": MessageType.AI_RESPONSE,
    "content": "Hello!",
    "timestamp": datetime.now().isoformat()
})

# Client → Server (JavaScript)
websocket.send(JSON.stringify({
    type: "start_conversation"
}));
```

---

## Best Practices

### 1. Luôn kiểm tra message type

```python
msg_type = data.get("type")
if msg_type not in MessageType.__members__.values():
    logger.warning(f"Unknown message type: {msg_type}")
    return
```

### 2. Sử dụng enum thay vì hardcode string

❌ **Không nên:**
```python
if msg_type == "start_conversation":
    pass
```

✅ **Nên:**
```python
if msg_type == MessageType.START_CONVERSATION:
    pass
```

### 3. Handle errors gracefully

```python
try:
    # Process message
    pass
except Exception as e:
    await websocket.send_json({
        "type": MessageType.ERROR,
        "error": str(e)
    })
```

### 4. Log message types

```python
logger.info(f"Received message type: {msg_type}")
logger.debug(f"Full message data: {data}")
```

---

## Troubleshooting

### Lỗi: "Unknown message type"

**Nguyên nhân:** Client gửi message type không hợp lệ.

**Giải pháp:**
- Kiểm tra frontend code
- Đảm bảo message type match với enum

### Lỗi: "Audio buffer is empty"

**Nguyên nhân:** Client gửi `audio_end` nhưng không gửi binary chunks.

**Giải pháp:**
- Kiểm tra frontend recording logic
- Đảm bảo gửi binary data trước `audio_end`

### Lỗi: "Conversation already started"

**Nguyên nhân:** Client gửi `start_conversation` nhiều lần.

**Giải pháp:**
- Chỉ gọi 1 lần khi khởi tạo
- Server tự động ignore duplicate calls

---

## Migration Guide

### Từ hardcode strings sang Enum

**Before:**
```python
if msg_type == "start_conversation":
    # ...
elif msg_type == "audio_start":
    # ...
```

**After:**
```python
from api.controller.message_type import MessageType

if msg_type == MessageType.START_CONVERSATION:
    # ...
elif msg_type == MessageType.AUDIO_START:
    # ...
```

### Update conversation_controller.py

Thêm import:
```python
from api.controller.message_type import MessageType
```

Replace hardcode strings:
```python
# Line 166
if msg_type == MessageType.START_CONVERSATION:
    # ...

# Line 227
elif msg_type == MessageType.AUDIO_START:
    # ...

# Line 236
elif msg_type == MessageType.AUDIO_END:
    # ...
```

---

## Tham khảo

- **File enum:** `/home/nguyenhuynh/Documents/english-ai/ai/api/controller/message_type.py`
- **Controller:** `/home/nguyenhuynh/Documents/english-ai/ai/api/controller/conversation_controller.py`
- **Handler:** `/home/nguyenhuynh/Documents/english-ai/ai/api/conversation/handler.py`
