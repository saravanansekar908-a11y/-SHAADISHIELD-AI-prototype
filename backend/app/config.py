from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_UPLOAD_DIR = ROOT_DIR / "uploads"
DEFAULT_DB_PATH = ROOT_DIR / "backend" / "shaadishield.db"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "ShaadiShield AI"
    app_mode: str = "LOCAL_DEMO"  # LOCAL_DEMO | AWS
    environment: str = "development"
    debug: bool = True

    secret_key: str = "shaadishield-local-demo-secret-key-change-in-production-2026"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 720
    guest_token_expire_days: int = 30

    backend_url: str = "http://localhost:8000"
    frontend_url: str = "http://localhost:5173"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    database_url: str = f"sqlite:///{DEFAULT_DB_PATH.as_posix()}"
    upload_dir: str = str(DEFAULT_UPLOAD_DIR)
    max_audio_size_mb: int = 25

    rate_limit_login_per_min: int = 30
    rate_limit_register_per_min: int = 60

    weather_api_key: str = ""
    weather_api_base_url: str = "https://api.openweathermap.org/data/2.5/weather"

    aws_region: str = "ap-south-1"
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_s3_bucket: str = ""
    aws_sqs_queue_url: str = ""
    aws_sns_topic_arn: str = ""
    aws_cognito_user_pool_id: str = ""
    aws_cognito_client_id: str = ""
    aws_cloudwatch_log_group: str = "/shaadishield/api"

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def aws_configured(self) -> bool:
        return (
            self.app_mode.upper() == "AWS"
            and bool(self.aws_access_key_id)
            and bool(self.aws_secret_access_key)
        )

    @property
    def s3_configured(self) -> bool:
        return self.aws_configured and bool(self.aws_s3_bucket)

    @property
    def sqs_configured(self) -> bool:
        return self.aws_configured and bool(self.aws_sqs_queue_url)

    @property
    def sns_configured(self) -> bool:
        return self.aws_configured and bool(self.aws_sns_topic_arn)

    @property
    def weather_api_configured(self) -> bool:
        return bool(self.weather_api_key)

    @property
    def upload_path(self) -> Path:
        p = Path(self.upload_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p


@lru_cache
def get_settings() -> Settings:
    return Settings()
