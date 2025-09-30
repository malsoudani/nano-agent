import logging
from json import dumps, loads

from boto3.session import Session
from botocore import client

from backend.settings import (
    AWS_ACCESS_KEY_ID,
    AWS_REGION_NAME,
    AWS_SECRET_ACCESS_KEY,
    AWS_STORAGE_BUCKET_NAME,
    LAMBDA_MOCK_CLIENT,
)


class LambdaMockClient:
    def invoke(self, *args, **kwargs):
        return {
            "statusCode": 200,
            "body": "Process completed successfully.",
        }


class LambdaClient:
    def __init__(self, logger: logging.Logger | None = None):
        self.lambda_client = self._get_client()
        self.logger = logger or logging.getLogger(__name__)

    @classmethod
    def factory(cls) -> "LambdaClient":
        return cls()

    _instance: "LambdaClient | None" = None

    @classmethod
    def singleton(cls) -> "LambdaClient":
        if not cls._instance:
            cls._instance = cls.factory()
        return cls._instance

    def _get_client(self):
        if LAMBDA_MOCK_CLIENT:
            return LambdaMockClient()

        return Session().client(
            "lambda",
            region_name=AWS_REGION_NAME,
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            config=client.Config(max_pool_connections=200, read_timeout=300),
        )

    def call_synchronously(
        self,
        func_name: str,
        payload: dict,
        needs_s3: bool = False,
        safely: bool = False,
    ) -> dict:
        call = self.trigger_lambda if safely else self.trigger_lambda_unsafe

        return call(
            needs_s3=needs_s3,
            lambda_function_name=func_name,
            payload=payload,
            invocation_type="RequestResponse",
        )

    # this method to do custom is only to call if the
    # caller wants to take care of the error handling
    def trigger_lambda_unsafe(
        self,
        lambda_function_name: str,
        payload: dict,
        invocation_type: str = "RequestResponse",
        needs_s3: bool = False,
    ) -> dict:
        if needs_s3:
            payload["bucket_name"] = AWS_STORAGE_BUCKET_NAME
        response = self.lambda_client.invoke(
            FunctionName=lambda_function_name,
            InvocationType=invocation_type,
            Payload=dumps(payload),
        )

        payload = response["Payload"].read()
        payload_string = payload.decode("utf-8")  # type: ignore

        return loads(payload_string)

    def trigger_lambda(
        self,
        lambda_function_name: str,
        payload: dict,
        invocation_type: str = "RequestResponse",
        needs_s3: bool = False,
    ) -> dict:

        result = self.trigger_lambda_unsafe(
            lambda_function_name=lambda_function_name,
            payload=payload,
            invocation_type=invocation_type,
            needs_s3=needs_s3,
        )

        if "errorMessage" in result.keys():
            self.logger.debug(
                f"""
                Request ID: {result['requestId']}.
                Error: {result['errorType']}.
                Stack Trace: {result['stackTrace']}.
                """
            )
            raise Exception(f"{result['requestId']} - {result['errorType']}")

        return result
