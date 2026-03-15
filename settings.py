import os
import json
from dotenv import load_dotenv
from pydantic import computed_field
from pydantic_settings import BaseSettings
from typing import Literal

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__)))
load_dotenv()


try:
    # First try to parse as JSON list
    origins_raw = os.getenv("BACKEND_CORS_ORIGINS", "")
    if origins_raw.strip().startswith("["):
        origins = json.loads(origins_raw)
        if not isinstance(origins, list):
            raise ValueError("BACKEND_CORS_ORIGINS must be a list")
    else:
        # Fallback to comma separated string
        origins = [o.strip() for o in origins_raw.split(",") if o.strip()]
        if not origins:
            # Default value if empty
            origins = [
                "http://localhost:5173",
                "http://localhost:3000",
                "http://localhost:3002",
            ]
except Exception:
    # Fallback to default if parsing fails
    origins = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://localhost:3002",
    ]


def _read_vapid_key(filepath: str) -> str:
    """Read VAPID key from file"""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read().strip()
    except FileNotFoundError:
        return ""


class Settings(BaseSettings):
    """Cấu hình Server"""

    ENVIRONMENT: Literal["development", "production"] = "development"
    BASE_DIR: str = BASE_DIR

    TRITON_HTTP_URL: str
    TRITON_GRPC_URL: str

    # 2. Khai báo thông tin Database cho cả 2 môi trường
    POSTGRES_SERVER: str
    POSTGRES_PORT: int

    # Production Database
    POSTGRES_DB: str = ""
    POSTGRES_USER: str = ""
    POSTGRES_PASSWORD: str = ""

    # Development Database
    POSTGRES_DEV_DB: str = ""
    POSTGRES_USER_DEV: str = ""
    POSTGRES_PASSWORD_DEV: str = ""

    # 3. Tự động tính toán DATABASE_URL dựa trên ENVIRONMENT
    @computed_field
    @property
    def DATABASE_URL(self) -> str:
        if self.ENVIRONMENT == "production":
            user = self.POSTGRES_USER
            password = self.POSTGRES_PASSWORD
            db_name = self.POSTGRES_DB
        else:
            user = self.POSTGRES_USER_DEV
            password = self.POSTGRES_PASSWORD_DEV
            db_name = self.POSTGRES_DEV_DB
        connection = f"postgresql://{user}:{password}@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{db_name}"
        return connection

    API_PREFIX: str = "/api/v1"
    BACKEND_CORS_ORIGINS: list[str] = origins

    """Cấu hình JWT"""
    ACCESS_TOKEN_EXPIRE_SECONDS: int = int(
        os.getenv("EXPIRE_TIME", str(60 * 60 * 24 * 30))
    )
    REFRESH_TOKEN_EXPIRE_SECONDS: int = int(
        os.getenv("REFRESH_EXPIRE_TIME", str(60 * 60 * 24 * 30))
    )  # mặc định 30 ngày (43200 phút)
    SECRET_KEY: str = os.getenv("SECRET_KEY")
    SECURITY_ALGORITHM: str = os.getenv("ALGORITHM")

    """Cấu hình logging"""
    LOGGING_CONFIG_FILE: str = os.path.join(BASE_DIR, "logging.ini")

    """Cấu hình cookie"""

    # Development (HTTP): Secure=False, SameSite=Lax
    # Production (HTTPS): Secure=True, SameSite=None
    @property
    def COOKIE_SECURE(self) -> bool:
        return self.ENVIRONMENT == "production"

    @property
    def COOKIE_SAMESITE(self) -> str:
        return "lax" if self.ENVIRONMENT == "development" else "none"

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
    MINIO_ENDPOINT: str = os.getenv("MINIO_ENDPOINT")
    MINIO_ACCESS_KEY: str = os.getenv("MINIO_ACCESS_KEY")
    MINIO_SECRET_KEY: str = os.getenv("MINIO_SECRET_KEY")
    MINIO_SECURE: bool = os.getenv("MINIO_SECURE")
    # @property
    # def MINIO_SECURE(self) -> bool:
    #     return self.ENVIRONMENT == "production"

    PRESIGNED_URL_EXPIRY: int = int(os.getenv("MINIO_PRESIGNED_URL_EXPIRY", "3600"))

    # Folder prefixes bên trong bucket
    MINIO_AUDIO_FOLDER: str = os.getenv("MINIO_AUDIO_FOLDER", "audio-files")
    MINIO_IMAGE_FOLDER: str = os.getenv("MINIO_IMAGE_FOLDER", "scenario-images")

    @computed_field
    @property
    def MINIO_BUCKET(self) -> str:
        """Bucket chính dựa trên môi trường: speakee-dev hoặc speakee-prod"""
        return "speakee-dev" if self.ENVIRONMENT == "development" else "speakee-prod"

    # Public URL for client access (use domain instead of localhost)
    MINIO_PUBLIC_URL: str = os.getenv("MINIO_PUBLIC_URL")

    API_KEYS_LIST: list[str] = json.loads(os.getenv("API_KEYS_GEMINI"))

    """Cấu hình BK LLM"""
    BK_LLM_MODEL: str = os.getenv("BK_LLM_MODEL")
    BK_LLM_BASE_URL: str = os.getenv("BK_LLM_BASE_URL")
    BK_API_KEY: str = os.getenv("BK_API_KEY")

    """Cấu hình Google OAuth"""
    GOOGLE_CLIENT_ID: str = os.getenv("GOOGLE_CLIENT_ID")
    GOOGLE_CLIENT_SECRET: str = os.getenv("GOOGLE_CLIENT_SECRET")
    GOOGLE_REDIRECT_URI: str = os.getenv("GOOGLE_REDIRECT_URI")

    """Cấu hình Web Push Notifications"""

    VAPID_PRIVATE_KEY: str = _read_vapid_key("private_key.pem")  # PEM for pywebpush
    VAPID_PUBLIC_KEY_PEM: str = _read_vapid_key("public_key.pem")  # PEM for pywebpush
    VAPID_PUBLIC_KEY: str = _read_vapid_key(
        "public_key_web.txt"
    )  # Web-push format for frontend
    VAPID_CLAIM_EMAIL: str = os.getenv("VAPID_CLAIM_EMAIL")


settings = Settings()
