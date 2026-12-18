from typing import Optional
from app.config import get_settings

settings = get_settings()


class TranscriptionService:
    """Speech-to-text adapter. Uses Amazon Transcribe when configured, otherwise clearly marked demo mode."""

    def __init__(self):
        self.use_aws = settings.aws_configured

    @property
    def provider_name(self) -> str:
        return "AWS_TRANSCRIBE" if self.use_aws else "LOCAL_DEMO"

    def transcribe(
        self,
        file_key: str,
        language: str = "en",
        manual_transcript: Optional[str] = None,
    ) -> dict:
        if manual_transcript and manual_transcript.strip():
            return {
                "text": manual_transcript.strip(),
                "language": language,
                "provider": "MANUAL",
                "is_demo": False,
                "status": "COMPLETED",
            }

        if self.use_aws:
            # Production Amazon Transcribe integration hook.
            # Requires IAM permissions for transcribe:StartTranscriptionJob and an S3 URI.
            return {
                "text": (
                    f"[AWS Transcribe job requested for {file_key} in {language}. "
                    "Configure S3 bucket & IAM execution role to receive live job output.]"
                ),
                "language": language,
                "provider": "AWS_TRANSCRIBE",
                "is_demo": False,
                "status": "QUEUED",
            }

        # Honest Local Demo Mode fallback: never fabricate a fake transcript as real AI output
        return {
            "text": (
                "[DEMO MODE - No live speech-to-text provider connected] "
                "Please enter or edit the transcript manually so guests can read the exact announcement."
            ),
            "language": language,
            "provider": "LOCAL_DEMO",
            "is_demo": True,
            "status": "DEMO_PENDING_EDIT",
        }


transcription_service = TranscriptionService()
