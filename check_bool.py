import os
from pydantic_settings import BaseSettings

# Mock environment
os.environ["MINIO_SECURE"] = "False"


class Settings(BaseSettings):
    MINIO_SECURE: bool = os.getenv("MINIO_SECURE")


settings = Settings()
print(f"MINIO_SECURE type: {type(settings.MINIO_SECURE)}")
print(f"MINIO_SECURE value: {settings.MINIO_SECURE}")

if settings.MINIO_SECURE is True:
    print(
        "CRITICAL: 'False' string resulted in True boolean (or remain string which is truthy)"
    )
else:
    print("OK: Parsed correctly")
