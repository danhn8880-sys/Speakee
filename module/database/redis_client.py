"""
Redis Client - Message Queue, Session Caching, Performance Cache
"""

from __future__ import annotations

import asyncio
import base64
import json
from datetime import datetime
from typing import Any, Dict, List, Optional

import redis.asyncio as redis
from redis import RedisError
from loguru import logger

from settings import settings


class RedisClient:
    """
    Redis Client hỗ trợ:
    - Message Queue (Redis Streams) cho async processing
    - Session caching với last_active tracking
    - Performance cache cho scenario data
    """

    _instance: Optional["RedisClient"] = None

    def __init__(self):
        """Khởi tạo Redis client từ settings.REDIS_URL"""
        self.redis: Optional[redis.Redis] = None
        self.stream_name = settings.REDIS_CONVERSATION_STREAM
        self.consumer_group = settings.REDIS_CONSUMER_GROUP

    @classmethod
    def get_instance(cls) -> "RedisClient":
        """Singleton pattern"""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    async def initialize(self) -> None:
        """
        Khởi tạo Redis connection và consumer group.
        Gọi khi app startup.
        """
        try:
            self.redis = redis.from_url(
                settings.REDIS_URL, encoding="utf-8", decode_responses=True
            )
            # Test connection
            await self.redis.ping()
            logger.info(f"✅ Redis connected: {settings.REDIS_URL}")

            # Tạo consumer group nếu chưa có
            try:
                await self.redis.xgroup_create(
                    self.stream_name, self.consumer_group, id="0", mkstream=True
                )
                logger.info(f"✅ Created consumer group: {self.consumer_group}")
            except redis.ResponseError as e:
                if "BUSYGROUP" in str(e):
                    logger.info(
                        f"📦 Consumer group already exists: {self.consumer_group}"
                    )
                else:
                    raise

        except RedisError as e:
            logger.warning(
                f"⚠️ Redis initialization failed: {e}. Continuing without Redis cache."
            )

    async def ping(self) -> bool:
        """Test Redis connection."""
        try:
            if self.redis:
                return await self.redis.ping()
            return False
        except RedisError as e:
            logger.warning(f"Error pinging Redis: {e}")
            return False

    async def close(self) -> None:
        """Đóng Redis connection. Gọi khi app shutdown."""
        try:
            if self.redis:
                await self.redis.close()
                logger.info("Redis connection closed")
        except RedisError as e:
            logger.warning(f"Error closing Redis: {e}")

    # ========================================
    # MESSAGE QUEUE (Redis Streams)
    # ========================================

    async def publish_conversation_message(
        self,
        session_id: int,
        user_audio: Optional[bytes] = None,
        user_text: Optional[str] = None,
        ai_audio: Optional[bytes] = None,
        ai_text: Optional[str] = None,
    ) -> str:
        """
        Publish conversation message vào Redis Stream.
        Worker Service sẽ consume để scoring và lưu trữ.

        Args:
            session_id: ID của session
            user_audio: Audio bytes từ user
            user_text: Text đã STT từ user
            ai_audio: Audio bytes từ AI (TTS output)
            ai_text: Text response từ AI

        Returns:
            Message ID trong stream
        """
        if not self.redis:
            raise RuntimeError("Redis not initialized")

        message = {
            "session_id": str(session_id),
            "timestamp": datetime.now().isoformat(),
            "user_text": user_text or "",
            "ai_text": ai_text or "",
        }

        # Encode audio to base64 nếu có
        if user_audio:
            message["user_audio_b64"] = base64.b64encode(user_audio).decode("utf-8")
        if ai_audio:
            message["ai_audio_b64"] = base64.b64encode(ai_audio).decode("utf-8")

        message_id = await self.redis.xadd(self.stream_name, message)
        logger.info(f"📤 Published message {message_id} for session {session_id}")
        return message_id

    async def consume_messages(
        self, consumer_name: str, count: int = 10, block_ms: int = 5000
    ) -> List[Dict[str, Any]]:
        """
        Consume messages từ Redis Stream (cho Worker Service).

        Args:
            consumer_name: Tên consumer (unique per worker instance)
            count: Số message tối đa để consume
            block_ms: Thời gian block chờ message mới

        Returns:
            List các messages
        """
        if not self.redis:
            raise RuntimeError("Redis not initialized")

        messages = await self.redis.xreadgroup(
            groupname=self.consumer_group,
            consumername=consumer_name,
            streams={self.stream_name: ">"},
            count=count,
            block=block_ms,
        )

        result = []
        for stream, stream_messages in messages:
            for message_id, data in stream_messages:
                result.append({"id": message_id, **data})

        return result

    async def ack_message(self, message_id: str) -> None:
        """
        Acknowledge message đã xử lý xong.

        Args:
            message_id: ID của message cần ack
        """
        if not self.redis:
            raise RuntimeError("Redis not initialized")

        await self.redis.xack(self.stream_name, self.consumer_group, message_id)
        logger.debug(f"✓ Acked message: {message_id}")

    async def get_pending_messages_for_session(
        self, session_id: int
    ) -> List[Dict[str, Any]]:
        """
        Get pending (unacknowledged) messages for a specific session from Redis Stream.

        Args:
            session_id: ID của session cần check

        Returns:
            List of pending messages for this session
        """
        if not self.redis:
            raise RuntimeError("Redis not initialized")

        try:
            # Get pending messages in consumer group using XPENDING
            # Format: XPENDING stream group [start end count] [consumer]
            pending_info = await self.redis.xpending_range(
                self.stream_name,
                self.consumer_group,
                min="-",
                max="+",
                count=100,  # Get up to 100 pending messages
            )

            # Filter messages by session_id
            session_pending = []
            for msg_info in pending_info:
                # Get message details to check session_id
                message_id = msg_info["message_id"]
                try:
                    # Read message content using XRANGE
                    messages = await self.redis.xrange(
                        self.stream_name, min=message_id, max=message_id, count=1
                    )
                    if messages:
                        _, message_data = messages[0]
                        msg_session_id = int(message_data.get("session_id", 0))
                        if msg_session_id == session_id:
                            session_pending.append(
                                {
                                    "message_id": message_id,
                                    "consumer": msg_info.get("consumer"),
                                    "time_since_delivered": msg_info.get(
                                        "time_since_delivered"
                                    ),
                                    "data": message_data,
                                }
                            )
                except Exception as e:
                    logger.warning(f"Failed to read message {message_id}: {e}")

            return session_pending
        except Exception as e:
            logger.error(f"Failed to get pending messages: {e}")
            return []

    async def wait_for_pending_tasks(
        self, session_id: int, timeout: int = 30, poll_interval: float = 0.5
    ) -> bool:
        """
        Wait for all pending feedback tasks for a session to complete.

        Args:
            session_id: ID của session
            timeout: Maximum time to wait in seconds (default: 30s)
            poll_interval: Time between checks in seconds (default: 0.5s)

        Returns:
            True if all tasks completed, False if timeout
        """
        if not self.redis:
            logger.warning("Redis not initialized, skipping pending task check")
            return True

        start_time = asyncio.get_event_loop().time()
        elapsed = 0

        while elapsed < timeout:
            pending = await self.get_pending_messages_for_session(session_id)

            if not pending:
                logger.info(f"✅ All feedback tasks completed for session {session_id}")
                return True

            logger.info(
                f"⏳ Waiting for {len(pending)} pending task(s) for session {session_id}... "
                f"({elapsed:.1f}s / {timeout}s)"
            )

            await asyncio.sleep(poll_interval)
            elapsed = asyncio.get_event_loop().time() - start_time

        # Timeout reached
        pending = await self.get_pending_messages_for_session(session_id)
        logger.warning(
            f"⚠️ Timeout waiting for feedback tasks. "
            f"Session {session_id} still has {len(pending)} pending task(s)"
        )
        return False

    # ========================================
    # SESSION CACHE
    # ========================================

    async def set_session_active(
        self,
        session_id: int,
        scenario_id: Optional[int] = None,
        user_id: Optional[int] = None,
        websocket_connected: bool = True,
    ) -> None:
        """
        Set session state khi WebSocket connect.

        Args:
            session_id: ID của session
            scenario_id: ID của scenario
            user_id: ID của user
            websocket_connected: WebSocket connection status
        """
        if not self.redis:
            raise RuntimeError("Redis not initialized")

        key = f"session:{session_id}"
        data = {
            "session_id": session_id,
            "scenario_id": scenario_id or "",
            "user_id": user_id or "",
            "websocket_connected": "1" if websocket_connected else "0",
            "last_active": datetime.now().isoformat(),
            "conversation_started": "0",
        }

        await self.redis.hset(key, mapping=data)
        await self.redis.expire(key, 3600)  # TTL 1 hour
        logger.info(f"📝 Session {session_id} cached in Redis")

    async def update_last_active(self, session_id: int) -> None:
        """Update last_active timestamp cho session."""
        if not self.redis:
            raise RuntimeError("Redis not initialized")

        key = f"session:{session_id}"
        await self.redis.hset(key, "last_active", datetime.now().isoformat())
        await self.redis.expire(key, 3600)  # Refresh TTL

    async def get_session_state(self, session_id: int) -> Optional[Dict[str, Any]]:
        """
        Get session state từ cache.

        Returns:
            Session data hoặc None nếu không tồn tại
        """
        if not self.redis:
            raise RuntimeError("Redis not initialized")

        key = f"session:{session_id}"
        data = await self.redis.hgetall(key)

        if not data:
            return None

        return {
            "session_id": int(data.get("session_id", 0)),
            "scenario_id": (
                int(data["scenario_id"]) if data.get("scenario_id") else None
            ),
            "user_id": int(data["user_id"]) if data.get("user_id") else None,
            "websocket_connected": data.get("websocket_connected") == "1",
            "last_active": data.get("last_active"),
            "conversation_started": data.get("conversation_started") == "1",
        }

    async def delete_session_state(self, session_id: int) -> None:
        """Xóa session state khỏi cache (khi WebSocket disconnect)."""
        try:
            if not self.redis:
                raise RuntimeError("Redis not initialized")

            key = f"session:{session_id}"
            await self.redis.delete(key)
            logger.info(f"🗑️ Session {session_id} removed from cache")
        except ValueError as e:
            logger.warning(f"Failed to cleanup session in Redis: {e}")

    # ========================================
    # CONVERSATION STATE
    # ========================================

    async def set_conversation_started(
        self, session_id: int, started: bool = True
    ) -> None:
        """Set conversation started state."""
        try:
            if not self.redis:
                raise RuntimeError("Redis not initialized")

            key = f"session:{session_id}"
            await self.redis.hset(key, "conversation_started", "1" if started else "0")
        except ValueError as e:
            logger.warning(f"Failed to set conversation_started in Redis: {e}")

    async def get_conversation_started(self, session_id: int) -> bool:
        """Get conversation started state."""
        try:
            if not self.redis:
                raise RuntimeError("Redis not initialized")

            key = f"session:{session_id}"
            value = await self.redis.hget(key, "conversation_started")
            return value == "1"
        except ValueError as e:
            logger.warning(f"Failed to check conversation_started in Redis: {e}")
            return False

    # ========================================
    # PERFORMANCE CACHE (Scenario)
    # ========================================

    async def cache_scenario(
        self, scenario_id: int, data: Dict[str, Any], ttl: int = 3600
    ) -> None:
        """
        Cache scenario data để tránh query DB lặp lại.

        Args:
            scenario_id: ID của scenario
            data: Scenario data dict
            ttl: Time to live (seconds)
        """
        if not self.redis:
            raise RuntimeError("Redis not initialized")

        key = f"scenario:{scenario_id}"
        await self.redis.set(key, json.dumps(data), ex=ttl)
        logger.debug(f"📦 Cached scenario {scenario_id}")

    async def get_cached_scenario(self, scenario_id: int) -> Optional[Dict[str, Any]]:
        """
        Get cached scenario data.

        Returns:
            Scenario data dict hoặc None nếu không có trong cache
        """
        if not self.redis:
            raise RuntimeError("Redis not initialized")

        key = f"scenario:{scenario_id}"
        data = await self.redis.get(key)

        if data:
            return json.loads(data)
        return None


# === Singleton instance ===
redis_client = RedisClient()


# === Helper functions ===


async def initialize_redis() -> None:
    """Khởi tạo Redis. Gọi trong app startup."""
    await redis_client.initialize()


async def close_redis() -> None:
    """Đóng Redis connection. Gọi trong app shutdown."""
    await redis_client.close()
