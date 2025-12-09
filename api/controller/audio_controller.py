# api/controller/audio_controller.py
import json
import uuid
from fastapi import APIRouter, UploadFile, File, Depends
from redis.asyncio import Redis

from module.database.redis.redis_client import get_redis
from settings import settings

router = APIRouter(prefix=f"{settings.API_PREFIX}/audio", tags=["audio"])


@router.post("/upload")
async def upload_audio(
    file: UploadFile = File(...),
    redis_client: Redis = Depends(get_redis),
):
    """
    Nhận file audio từ client và đẩy job vào Redis queue.
    Ở đây minh họa: gửi metadata + path/bytes, worker sẽ lấy trong queue để xử lý.
    """
    job_id = str(uuid.uuid4())

    # Demo 1: đọc toàn bộ bytes (không tối ưu nếu file rất lớn)
    content = await file.read()

    payload = {
        "job_id": job_id,
        "filename": file.filename,
        "content_type": file.content_type,
        # Thực tế: NÊN lưu audio lên MinIO/S3 và chỉ gửi URL/path vào Redis
        # Ở đây demo, mình tạm gửi length để worker biết
        "size": len(content),
        # "data": base64.b64encode(content).decode("ascii"),  # nếu bạn muốn gửi thẳng data qua Redis (không khuyến khích)
    }

    # Đẩy job vào queue Redis (list)
    # Worker sẽ BRPOP settings.REDIS_AUDIO_QUEUE để nhận job
    await redis_client.lpush(settings.REDIS_AUDIO_QUEUE, json.dumps(payload))

    return {
        "job_id": job_id,
        "status": "queued",
        "queue": settings.REDIS_AUDIO_QUEUE,
    }
