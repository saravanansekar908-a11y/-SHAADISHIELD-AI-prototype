import re
import uuid
from pathlib import Path
from typing import Tuple
from app.config import get_settings

settings = get_settings()

SAFE_EXT_RE = re.compile(r"[^a-zA-Z0-9.]")


class S3StorageService:
    """Stores voice recordings locally in demo mode or on Amazon S3 when AWS_MODE is enabled."""

    def __init__(self):
        self.use_s3 = settings.s3_configured
        self.upload_dir = settings.upload_path
        self._s3_client = None
        if self.use_s3:
            import boto3
            self._s3_client = boto3.client(
                "s3",
                region_name=settings.aws_region,
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
            )

    @property
    def provider_name(self) -> str:
        return "AWS_S3" if self.use_s3 else "LOCAL_DEMO"

    def save_audio(self, event_code: str, original_filename: str, content: bytes, mime_type: str) -> Tuple[str, str]:
        ext = Path(original_filename or "recording.webm").suffix.lower() or ".webm"
        ext = SAFE_EXT_RE.sub("", ext)[:10]
        if not ext.startswith("."):
            ext = ".webm"
        file_key = f"{event_code}/{uuid.uuid4().hex}{ext}"

        if self.use_s3 and self._s3_client:
            self._s3_client.put_object(
                Bucket=settings.aws_s3_bucket,
                Key=file_key,
                Body=content,
                ContentType=mime_type,
            )
            return file_key, "AWS_S3"

        dest = self.upload_dir / file_key
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)
        return file_key, "LOCAL_DEMO"

    def get_local_path(self, file_key: str) -> Path:
        # Prevent path traversal
        resolved = (self.upload_dir / file_key).resolve()
        base = self.upload_dir.resolve()
        if not str(resolved).startswith(str(base)):
            raise ValueError("Invalid file key")
        return resolved

    def read_audio_bytes(self, file_key: str) -> bytes:
        if self.use_s3 and self._s3_client:
            obj = self._s3_client.get_object(Bucket=settings.aws_s3_bucket, Key=file_key)
            return obj["Body"].read()
        path = self.get_local_path(file_key)
        return path.read_bytes()

    def exists(self, file_key: str) -> bool:
        if self.use_s3 and self._s3_client:
            try:
                self._s3_client.head_object(Bucket=settings.aws_s3_bucket, Key=file_key)
                return True
            except Exception:
                return False
        try:
            return self.get_local_path(file_key).is_file()
        except ValueError:
            return False


storage_service = S3StorageService()
