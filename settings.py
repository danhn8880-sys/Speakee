import os
import json
from dotenv import load_dotenv
from pydantic_settings import BaseSettings

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__)))
load_dotenv()

POSTGRES_USER = os.getenv("POSTGRES_USER")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD")
POSTGRES_DB = os.getenv("POSTGRES_DB")
POSTGRES_PORT = os.getenv("POSTGRES_PORT")
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "localhost")

origins = [
    o.strip()
    for o in os.getenv(
        "BACKEND_CORS_ORIGINS", "http://localhost:5173, http://localhost:3000"
    ).split(",")
    if o.strip()
]

IS_DEV = os.getenv("DEV", "false").lower() == "true"


class Settings(BaseSettings):
    """Cấu hình Server"""

    DEV: bool = IS_DEV
    API_PREFIX: str = "/be/v1"
    BACKEND_CORS_ORIGINS: list[str] = origins
    DATABASE_URL: str = (
        f"postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"
    )

    """Cấu hình JWT"""
    ACCESS_TOKEN_EXPIRE_SECONDS: int = int(os.getenv("EXPIRE_TIME"))
    REFRESH_TOKEN_EXPIRE_SECONDS: int = int(
        os.getenv("REFRESH_EXPIRE_TIME", "43200")
    )  # mặc định 30 ngày (43200 phút)
    SECRET_KEY: str = os.getenv("SECRET_KEY")
    SECURITY_ALGORITHM: str = os.getenv("ALGORITHM")

    """Cấu hình logging"""
    LOGGING_CONFIG_FILE: str = os.path.join(BASE_DIR, "logging.ini")

    """Cấu hình cookie"""
    # Development (HTTP): Secure=False, SameSite=Lax
    # Production (HTTPS): Secure=True, SameSite=None
    COOKIE_SECURE: bool = not IS_DEV
    COOKIE_SAMESITE: str = "lax" if IS_DEV else "none"
    COOKIE_DOMAIN: str | None = None  # host-only cookie tại API domain
    COOKIE_PATH: str = "/"

    """Cấu hình Redis"""
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    # Redis Message Queue config
    REDIS_CONVERSATION_STREAM: str = os.getenv(
        "REDIS_CONVERSATION_STREAM", "conversation:messages"
    )
    REDIS_CONSUMER_GROUP: str = os.getenv("REDIS_CONSUMER_GROUP", "worker_group")

    """Cấu hình MinIO"""
    MINIO_ENDPOINT: str = os.getenv("MINIO_ENDPOINT", "localhost:9010")
    MINIO_ACCESS_KEY: str = os.getenv("MINIO_ACCESS_KEY", "minioadmin")
    MINIO_SECRET_KEY: str = os.getenv("MINIO_SECRET_KEY", "minioadmin")
    MINIO_SECURE: bool = os.getenv("MINIO_SECURE", "false").lower() == "true"
    PRESIGNED_URL_EXPIRY: int = int(os.getenv("MINIO_PRESIGNED_URL_EXPIRY", "3600"))
    MINIO_AUDIO_BUCKET: str = os.getenv("MINIO_AUDIO_BUCKET", "audio-files")
    MINIO_IMAGE_BUCKET: str = os.getenv("MINIO_IMAGE_BUCKET", "scenario-images")
    # Public URL for client access (use domain instead of localhost)
    MINIO_PUBLIC_URL: str = os.getenv("MINIO_PUBLIC_URL")

    API_KEYS_LIST: list[str] = json.loads(os.getenv("API_KEYS_GEMINI"))


settings = Settings()
