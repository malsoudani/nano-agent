from json import dumps
from uuid import uuid4

from boto3.session import Session

from backend.settings import (
    AWS_ACCESS_KEY_ID,
    AWS_REGION_NAME,
    AWS_SECRET_ACCESS_KEY,
    SQS_PUBLISHER_MOCK_CLIENT,
)


class SqsPublisherMockClient:
    def send_message(self, *args, **kwargs):
        pass

    def send_message_batch(self, *args, **kwargs):
        pass


class SqsPublisherClient:
    def __init__(self):
        self.sqs_client = self._get_client()

    @classmethod
    def factory(cls) -> "SqsPublisherClient":
        return cls()

    def _get_client(self):
        if SQS_PUBLISHER_MOCK_CLIENT:
            return SqsPublisherMockClient()

        return Session().client(
            "sqs",
            region_name=AWS_REGION_NAME,
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
        )

    def publish(self, queue_url: str, message: dict) -> None:
        self.sqs_client.send_message(
            QueueUrl=queue_url, MessageBody=dumps(message), MessageGroupId=str(uuid4())
        )

    def publish_batch(self, queue_url: str, messages: list[dict]) -> None:
        message_group_id: str = str(uuid4())
        message_entries: list = [
            {
                "Id": str(uuid4()),
                "MessageBody": dumps(message),
                "MessageGroupId": message_group_id,
            }
            for message in messages
        ]

        self.sqs_client.send_message_batch(QueueUrl=queue_url, Entries=message_entries)
