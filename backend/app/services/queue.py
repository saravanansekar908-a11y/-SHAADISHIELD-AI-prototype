import json
from app.config import get_settings

settings = get_settings()


class QueueService:
    """Background job queue adapter (Amazon SQS in AWS mode, direct in-process async in local demo)."""

    def __init__(self):
        self.use_sqs = settings.sqs_configured
        self._client = None
        if self.use_sqs:
            import boto3
            self._client = boto3.client(
                "sqs",
                region_name=settings.aws_region,
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
            )

    @property
    def provider_name(self) -> str:
        return "AWS_SQS" if self.use_sqs else "LOCAL_INLINE"

    def enqueue(self, job_type: str, payload: dict) -> dict:
        if self.use_sqs and self._client:
            resp = self._client.send_message(
                QueueUrl=settings.aws_sqs_queue_url,
                MessageBody=json.dumps({"job_type": job_type, "payload": payload}),
            )
            return {"provider": "AWS_SQS", "message_id": resp.get("MessageId"), "queued": True}
        return {"provider": "LOCAL_INLINE", "queued": False, "job_type": job_type}


queue_service = QueueService()
