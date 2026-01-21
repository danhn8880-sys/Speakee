"""
MinIO Client - Xử lý lưu trữ audio files với MinIO/S3 compatible storage
"""

from datetime import timedelta
from io import BytesIO
from typing import BinaryIO, Optional

from loguru import logger
from minio import Minio, S3Error

from settings import settings


class MinioClient:
    """MinIO Client để quản lý audio files"""

    _instance: Optional["MinioClient"] = None

    def __init__(self):
        """Khởi tạo MinIO client"""
        self.client = Minio(
            endpoint=settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE,
        )
        self.initialize_buckets()
        logger.info(
            f"MinIO client initialized with endpoint: {settings.MINIO_ENDPOINT}"
        )

    @classmethod
    def get_instance(cls) -> "MinioClient":
        """Singleton pattern để lấy instance của MinioClient"""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def initialize_buckets(self) -> None:
        """
        Khởi tạo bucket chính khi startup.
        Tạo bucket nếu chưa tồn tại và set public policy cho audio-files.
        """
        import json

        bucket_name = settings.MINIO_BUCKET
        try:
            if not self.client.bucket_exists(bucket_name):
                self.client.make_bucket(bucket_name)
                logger.info(f"✅ Created bucket: {bucket_name}")
            else:
                logger.info(f"📦 Bucket already exists: {bucket_name}")

            # Set public read policy cho audio-files và pronunciation prefixes
            policy = {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Effect": "Allow",
                        "Principal": {"AWS": "*"},
                        "Action": ["s3:GetObject"],
                        "Resource": [
                            f"arn:aws:s3:::{bucket_name}/{settings.MINIO_AUDIO_FOLDER}/*",
                            f"arn:aws:s3:::{bucket_name}/pronunciation/*",
                        ],
                    }
                ],
            }
            self.client.set_bucket_policy(bucket_name, json.dumps(policy))
            logger.info(f"✅ Set public read policy for {bucket_name}")
        except S3Error as e:
            logger.error(f"❌ Error initializing bucket {bucket_name}: {e}")
            raise

    def upload_audio(
        self,
        file_data: bytes | BytesIO | BinaryIO,
        object_name: str,
        content_type: str = "audio/wav",
        bucket_name: Optional[str] = None,
    ) -> str:
        """
        Upload audio file lên MinIO.

        Args:
            file_data: Dữ liệu audio (bytes, BytesIO hoặc file object)
            object_name: Tên object trên MinIO (ví dụ: "sessions/123/audio_001.wav")
            content_type: MIME type của file (default: audio/wav)
            bucket_name: Tên bucket (default: speakee-dev hoặc speakee-prod)

        Returns:
            str: Object name đã upload (với folder prefix)

        Raises:
            S3Error: Nếu có lỗi khi upload
        """
        bucket = bucket_name or settings.MINIO_BUCKET
        # Thêm folder prefix: audio-files/object_name
        full_object_name = f"{settings.MINIO_AUDIO_FOLDER}/{object_name}"

        # Convert bytes to BytesIO if needed
        if isinstance(file_data, bytes):
            file_data = BytesIO(file_data)
            file_data.seek(0)

        # Get file size
        if hasattr(file_data, "seek") and hasattr(file_data, "tell"):
            current_pos = file_data.tell()
            file_data.seek(0, 2)  # Seek to end
            file_size = file_data.tell()
            file_data.seek(current_pos)  # Reset to original position
        else:
            # If we can't determine size, read all content
            content = file_data.read()
            file_size = len(content)
            file_data = BytesIO(content)

        try:
            self.client.put_object(
                bucket_name=bucket,
                object_name=full_object_name,
                data=file_data,
                length=file_size,
                content_type=content_type,
            )
            logger.info(f"✅ Uploaded audio: {full_object_name} ({file_size} bytes)")
            return full_object_name
        except S3Error as e:
            logger.error(f"❌ Error uploading audio {full_object_name}: {e}")
            raise

    def upload_image(
        self,
        file_data: bytes | BytesIO | BinaryIO,
        object_name: str,
        content_type: str = "image/png",
        bucket_name: Optional[str] = None,
    ) -> str:
        """
        Upload image file lên MinIO.

        Args:
            file_data: Dữ liệu image (bytes, BytesIO hoặc file object)
            object_name: Tên object trên MinIO (ví dụ: "scenarios/123/cover.png")
            content_type: MIME type của file (default: image/png)
            bucket_name: Tên bucket (default: speakee-dev hoặc speakee-prod)

        Returns:
            str: Object name đã upload (với folder prefix)

        Raises:
            S3Error: Nếu có lỗi khi upload
        """
        bucket = bucket_name or settings.MINIO_BUCKET
        # Thêm folder prefix: scenario-images/object_name
        full_object_name = f"{settings.MINIO_IMAGE_FOLDER}/{object_name}"

        # Convert bytes to BytesIO if needed
        if isinstance(file_data, bytes):
            file_data = BytesIO(file_data)
            file_data.seek(0)

        # Get file size
        if hasattr(file_data, "seek") and hasattr(file_data, "tell"):
            current_pos = file_data.tell()
            file_data.seek(0, 2)  # Seek to end
            file_size = file_data.tell()
            file_data.seek(current_pos)  # Reset to original position
        else:
            # If we can't determine size, read all content
            content = file_data.read()
            file_size = len(content)
            file_data = BytesIO(content)

        try:
            self.client.put_object(
                bucket_name=bucket,
                object_name=full_object_name,
                data=file_data,
                length=file_size,
                content_type=content_type,
            )
            logger.info(f"✅ Uploaded image: {full_object_name} ({file_size} bytes)")
            return full_object_name
        except S3Error as e:
            logger.error(f"❌ Error uploading image {full_object_name}: {e}")
            raise

    def get_image_url(
        self,
        object_name: str,
        bucket_name: Optional[str] = None,
        use_presigned: bool = False,
        expiry_seconds: Optional[int] = None,
    ) -> str:
        """
        Get URL for image file accessible by clients.

        For public buckets, returns a simple public URL.
        For private buckets, use use_presigned=True to get a signed URL.

        Args:
            object_name: Tên object trên MinIO (đã bao gồm folder prefix)
            bucket_name: Tên bucket (default: speakee-dev hoặc speakee-prod)
            use_presigned: Dùng presigned URL thay vì public URL
            expiry_seconds: Thời gian hết hạn URL (giây, default: 3600)

        Returns:
            str: Public URL hoặc Presigned URL
        """
        bucket = bucket_name or settings.MINIO_BUCKET

        if use_presigned:
            # Generate presigned URL and replace internal endpoint with public URL
            expiry = expiry_seconds or settings.PRESIGNED_URL_EXPIRY
            try:
                internal_url = self.client.presigned_get_object(
                    bucket_name=bucket,
                    object_name=object_name,
                    expires=timedelta(seconds=expiry),
                )
                public_url = internal_url.replace(
                    f"http://{settings.MINIO_ENDPOINT}", settings.MINIO_PUBLIC_URL
                )
                logger.debug(f"Generated presigned URL for image: {object_name}")
                return public_url
            except S3Error as e:
                logger.error(
                    f"❌ Error generating presigned URL for {object_name}: {e}"
                )
                raise
        else:
            # Public URL (no signature needed - bucket must be public)
            url = f"{settings.MINIO_PUBLIC_URL}/{bucket}/{object_name}"
            logger.debug(f"Generated public URL for image: {object_name}")
            return url

    def download_audio(
        self, object_name: str, bucket_name: Optional[str] = None
    ) -> bytes:
        """
        Download audio file từ MinIO.

        Args:
            object_name: Tên object trên MinIO (đã bao gồm folder prefix)
            bucket_name: Tên bucket (default: speakee-dev hoặc speakee-prod)

        Returns:
            bytes: Nội dung file audio

        Raises:
            S3Error: Nếu có lỗi khi download
        """
        bucket = bucket_name or settings.MINIO_BUCKET

        try:
            response = self.client.get_object(bucket, object_name)
            data = response.read()
            response.close()
            response.release_conn()
            logger.info(f"✅ Downloaded audio: {object_name} ({len(data)} bytes)")
            return data
        except S3Error as e:
            logger.error(f"❌ Error downloading audio {object_name}: {e}")
            raise

    def get_public_audio_url(
        self,
        object_name: str,
        bucket_name: Optional[str] = None,
    ) -> str:
        """
        Get public URL for audio file (for public prefixes like pronunciation/)

        Args:
            object_name: Tên object trên MinIO (đã bao gồm folder prefix)
            bucket_name: Tên bucket (default: speakee-dev hoặc speakee-prod)

        Returns:
            str: Public URL
        """
        bucket = bucket_name or settings.MINIO_BUCKET
        url = f"{settings.MINIO_PUBLIC_URL}/{bucket}/{object_name}"
        logger.debug(f"Generated public URL for audio: {object_name}")
        return url

    def get_presigned_url(
        self,
        object_name: str,
        bucket_name: Optional[str] = None,
        expiry_seconds: Optional[int] = None,
    ) -> str:
        """
        Tạo public URL để truy cập audio file (không hết hạn).

        Args:
            object_name: Tên object trên MinIO (đã bao gồm folder prefix)
            bucket_name: Tên bucket (default: speakee-dev hoặc speakee-prod)
            expiry_seconds: Không sử dụng (giữ để tương thích)

        Returns:
            str: Public URL
        """
        bucket = bucket_name or settings.MINIO_BUCKET

        # Return public URL (no expiry) - bucket must be set to public
        internal_url = f"{settings.MINIO_PUBLIC_URL}/{bucket}/{object_name}"
        public_url = internal_url.replace(
            f"http://{settings.MINIO_ENDPOINT}", settings.MINIO_PUBLIC_URL
        )
        logger.debug(f"Generated public URL for: {object_name}")
        return public_url

    def delete_audio(self, object_name: str, bucket_name: Optional[str] = None) -> bool:
        """
        Xóa audio file khỏi MinIO.

        Args:
            object_name: Tên object trên MinIO (đã bao gồm folder prefix)
            bucket_name: Tên bucket (default: speakee-dev hoặc speakee-prod)

        Returns:
            bool: True nếu xóa thành công

        Raises:
            S3Error: Nếu có lỗi khi xóa
        """
        bucket = bucket_name or settings.MINIO_BUCKET

        try:
            self.client.remove_object(bucket, object_name)
            logger.info(f"🗑️ Deleted audio: {object_name}")
            return True
        except S3Error as e:
            logger.error(f"❌ Error deleting audio {object_name}: {e}")
            raise

    def audio_exists(self, object_name: str, bucket_name: Optional[str] = None) -> bool:
        """
        Kiểm tra audio file có tồn tại không.

        Args:
            object_name: Tên object trên MinIO (đã bao gồm folder prefix)
            bucket_name: Tên bucket (default: speakee-dev hoặc speakee-prod)

        Returns:
            bool: True nếu file tồn tại
        """
        bucket = bucket_name or settings.MINIO_BUCKET

        try:
            self.client.stat_object(bucket, object_name)
            return True
        except S3Error as e:
            if e.code == "NoSuchKey":
                return False
            raise


minio_client = MinioClient()
