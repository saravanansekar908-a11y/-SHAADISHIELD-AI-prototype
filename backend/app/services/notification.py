from typing import Optional
from app.config import get_settings

settings = get_settings()


class NotificationService:
    """Adapter for external notification delivery (Amazon SNS / SMS / Push)."""

    def __init__(self):
        self.use_sns = settings.sns_configured
        self._client = None
        if self.use_sns:
            import boto3
            self._client = boto3.client(
                "sns",
                region_name=settings.aws_region,
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
            )

    @property
    def provider_name(self) -> str:
        return "AWS_SNS" if self.use_sns else "LOCAL_WEBSOCKET"

    def publish_sms_or_topic(self, message: str, phone_number: Optional[str] = None, subject: str = "ShaadiShield AI") -> dict:
        if self.use_sns and self._client:
            params = {"Message": message, "Subject": subject}
            if phone_number:
                params["PhoneNumber"] = phone_number
            else:
                params["TopicArn"] = settings.aws_sns_topic_arn
            resp = self._client.publish(**params)
            return {"queued": True, "provider": "AWS_SNS", "message_id": resp.get("MessageId")}
        return {"queued": False, "provider": "LOCAL_WEBSOCKET", "reason": "SNS not configured (LOCAL_DEMO mode)"}


notification_service = NotificationService()
