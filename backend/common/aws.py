import logging

import boto3

from backend import settings

logger = logging.getLogger(__name__)


class EC2Explorer:
    def __init__(self):
        self.client = self._get_client()

    def _get_client(self):
        return boto3.client(
            "ec2",
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION_NAME,
        )

    def describe_instances(self):
        return self.client.describe_instances()


class CloudFrontExplorer:
    def __init__(self):
        self.client = self._get_client()

    def _get_client(self):
        return boto3.client(
            "cloudfront",
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION_NAME,
        )

    def describe_instances(self):
        return self.client.list_distributions()
