"""
Celery Tasks - Conversation Processing Worker

Chạy worker:
    celery -A module.worker.tasks worker --loglevel=info

Flow:
1. Conversation controller publish message vào Redis
2. Celery worker consume và xử lý
3. Scoring → Save DB → Upload MinIO
"""

import base64
import os
import sys
from datetime import datetime
from typing import Optional

from celery import Celery
from loguru import logger

from module.database.minio_client import MinioClient
from module.database.postgre.database import SessionLocal
from module.database.postgre.tables import Sentence

# Add project root để import modules
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from module.domain.feedback.feedback import Feedback
from settings import settings

# ========================================
# CELERY APP CONFIGURATION
# ========================================

app = Celery("english_ai_worker", broker=settings.REDIS_URL, backend=settings.REDIS_URL)

# Celery config
app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    # Retry settings
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    # Result expiry
    result_expires=3600,
    # Worker settings
    worker_prefetch_multiplier=1,
)


# ========================================
# HELPER FUNCTIONS
# ========================================


def get_feedback_pipeline():
    """Lazy load Feedback để tránh import lúc startup"""
    try:
        return Feedback()
    except Exception as e:
        logger.error(f"Failed to load Feedback: {e}")
        return None


def get_minio_client():
    """Lazy load MinIO client"""
    try:
        client = MinioClient.get_instance()
        client.initialize_buckets()
        return client
    except Exception as e:
        logger.error(f"Failed to load MinioClient: {e}")
        return None


# ========================================
# CELERY TASKS
# ========================================


@app.task(bind=True, name="tasks.process_conversation_message", max_retries=3)
def process_conversation_message(
    self,
    session_id: int,
    user_text: str,
    ai_text: list[str],
    user_audio_b64: Optional[str] = None,
    ai_audio_b64: Optional[list[str]] = None,
    timestamp: Optional[str] = None,
):
    """
    Xử lý một conversation message:
    1. Decode audio từ base64
    2. Scoring với Feedback
    3. Upload audio lên MinIO
    4. Save feedback vào PostgreSQL

    Args:
        session_id: ID của session
        user_text: Text đã STT từ user
        ai_text: List of AI text sentences (from previous turn)
        user_audio_b64: Base64 encoded user audio
        ai_audio_b64: List of base64 encoded AI audio (from previous turn)
        timestamp: Timestamp của message
    """
    logger.info(f"📨 Processing conversation for session {session_id}")

    timestamp = timestamp or datetime.now().isoformat()

    # 1. Decode audio từ base64
    user_audio = None
    ai_audio_list: list[bytes] = []

    if user_audio_b64:
        try:
            user_audio = base64.b64decode(user_audio_b64)
            logger.info(f"Decoded user audio: {len(user_audio)} bytes")
        except Exception as e:
            logger.error(f"Failed to decode user audio: {e}")

    if ai_audio_b64:
        for i, audio_b64 in enumerate(ai_audio_b64):
            try:
                audio_bytes = base64.b64decode(audio_b64)
                ai_audio_list.append(audio_bytes)
                logger.info(f"Decoded AI audio [{i}]: {len(audio_bytes)} bytes")
            except Exception as e:
                logger.error(f"Failed to decode AI audio [{i}]: {e}")

    # 2. Scoring với Feedback
    conversation_history = []

    for text in ai_text:
        conversation_history.append({"role": "ai", "content": text})

    conversation_history.append({"role": "user", "content": user_text})

    feedback_result = None
    if user_audio and user_text:
        pipeline = get_feedback_pipeline()
        if pipeline:
            try:
                logger.info("🎯 Running Feedback.analyze()...")
                # Feedback.analyze là async, cần wrap
                import asyncio

                current_ai_text = ai_text[0] if ai_text else ""

                feedback_result = asyncio.run(
                    pipeline.analyze(
                        user_audio=user_audio,
                        user_text=user_text,
                        ai_text=current_ai_text,
                        conversation_history=conversation_history[
                            :-1
                        ],  # Exclude current user message
                        language="en",
                    )
                )

                logger.info(
                    f"✅ Scoring complete: overall={feedback_result.overall_score:.2f}"
                )
            except Exception as e:
                logger.error(f"❌ Scoring failed: {e}")

    # 3. Upload audio to MinIO
    user_audio_url = None
    ai_audio_urls: list[str] = []
    minio_client = get_minio_client()

    if minio_client:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")

        if user_audio:
            try:
                object_name = f"sessions/{session_id}/user_{ts}.webm"
                # upload_audio trả về full path với folder prefix (audio-files/...)
                full_object_name = minio_client.upload_audio(user_audio, object_name)
                user_audio_url = minio_client.get_presigned_url(full_object_name)
                logger.info(f"✅ Uploaded user audio: {full_object_name}")
            except Exception as e:
                logger.error(f"❌ Failed to upload user audio: {e}")

        # Upload each AI audio and collect URLs
        for i, audio_bytes in enumerate(ai_audio_list):
            try:
                object_name = f"sessions/{session_id}/ai_{ts}_{i}.wav"
                # upload_audio trả về full path với folder prefix (audio-files/...)
                full_object_name = minio_client.upload_audio(audio_bytes, object_name)
                url = minio_client.get_presigned_url(full_object_name)
                ai_audio_urls.append(url)
                logger.info(f"✅ Uploaded AI audio [{i}]: {full_object_name}")
            except Exception as e:
                logger.error(f"❌ Failed to upload AI audio [{i}]: {e}")

    # 4. Save to PostgreSQL
    try:
        save_to_database(
            session_id=session_id,
            user_content=user_text,
            ai_contents=ai_text,
            user_audio_url=user_audio_url,
            ai_audio_urls=ai_audio_urls,
            feedback_result=feedback_result,
        )
        logger.info(f"✅ Saved to database for session {session_id}")
    except Exception as e:
        logger.error(f"❌ Failed to save to database: {e}")
        # Retry on database errors
        raise self.retry(exc=e, countdown=5)

    return {
        "status": "success",
        "session_id": session_id,
        "user_audio_url": user_audio_url,
        "ai_audio_urls": ai_audio_urls,
        "has_feedback": feedback_result is not None,
    }


def save_to_database(
    session_id: int,
    user_content: str,
    ai_contents: list[str],
    user_audio_url: Optional[str],
    ai_audio_urls: list[str],
    feedback_result,
):
    """Lưu sentence và feedback vào PostgreSQL (Celery context)"""
    # Dùng SessionLocal thay vì fastapi_sqlalchemy.db vì worker chạy ngoài FastAPI context

    # Prepare feedback data
    pronunciation_feedback = None
    fluency_feedback = None
    accuracy_feedback = None
    development_feedback = None
    vocabulary_feedback = None

    if feedback_result:
        if hasattr(feedback_result, "pronunciation") and feedback_result.pronunciation:
            pronunciation_feedback = feedback_result.pronunciation.model_dump()
        if hasattr(feedback_result, "fluency") and feedback_result.fluency:
            fluency_feedback = feedback_result.fluency.model_dump()
        if hasattr(feedback_result, "accuracy") and feedback_result.accuracy:
            accuracy_feedback = feedback_result.accuracy.model_dump()
        if hasattr(feedback_result, "development") and feedback_result.development:
            development_feedback = feedback_result.development.model_dump()
        if hasattr(feedback_result, "vocabulary") and feedback_result.vocabulary:
            vocabulary_feedback = feedback_result.vocabulary.model_dump()

    # Create Message objects for the new schema
    # user_content is a single Message object
    user_message = {"content": user_content, "audio_url": user_audio_url or ""}

    # ai_content is a List[Message] - pair text with audio URL
    ai_messages = []
    for i, text in enumerate(ai_contents):
        audio_url = ai_audio_urls[i] if i < len(ai_audio_urls) else ""
        ai_messages.append({"content": text, "audio_url": audio_url})

    # Create sentence record with new schema
    sentence = Sentence(
        session_id=session_id,
        user_content=user_message,
        ai_content=ai_messages,
        pronunciation_feedback=pronunciation_feedback,
        fluency_feedback=fluency_feedback,
        accuracy_feedback=accuracy_feedback,
        development_feedback=development_feedback,
        vocabulary_feedback=vocabulary_feedback,
    )

    # Sử dụng SessionLocal context manager
    session = SessionLocal()
    try:
        session.add(sentence)
        session.commit()
        session.refresh(sentence)
        logger.info(f"💾 Created sentence record: id={sentence.id}")
    except Exception as e:
        session.rollback()
        logger.error(f"Database error: {e}")
        raise
    finally:
        session.close()


# ========================================
# ADDITIONAL UTILITY TASKS
# ========================================


@app.task(name="tasks.health_check")
def health_check():
    """Health check task để kiểm tra worker hoạt động"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}
