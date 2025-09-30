import logging
from collections.abc import Callable
from io import BytesIO
from uuid import UUID, uuid4

import requests

from backend.common.exceptions import InternalException
from backend.common.files.domains import FileDomain, UploadUrlDomain
from backend.common.files.models import File
from backend.common.integrations.lambda_client.service import LambdaClient
from backend.common.integrations.s3.storage import MockS3Storage, S3Storage
from backend.common.nanoid import NanoIdType, generate_custom_nanoid
from backend.common.utils import make_lazy
from backend.settings import DOCUMENT_MOCK_STORAGE, PROCESS_S3_CHANGES_LAMBDA


class FileUploadFailed(InternalException): ...


class FileService:
    def __init__(
        self,
        lambda_client: LambdaClient | None = None,
        logger: logging.Logger | None = None,
    ):
        # Avoid making a call to S3 on instantiation
        self.storage = make_lazy(self.get_storage_backend)

        self.lambda_client = lambda_client or LambdaClient.singleton()
        self.logger = logger or logging.getLogger(__name__)

    _instance: "FileService | None" = None

    @classmethod
    def singleton(cls) -> "FileService":
        if not cls._instance:
            cls._instance = cls.factory()
        return cls._instance

    @classmethod
    def factory(cls) -> "FileService":
        return cls()

    def get_storage_backend(self):
        return MockS3Storage() if DOCUMENT_MOCK_STORAGE else S3Storage()

    def get_for_id(self, file_id: UUID) -> FileDomain:
        try:
            file = File.objects.get(id=file_id)
        except File.DoesNotExist:
            raise FileNotFoundError(f"File with ID {file_id} not found")
        else:
            return FileDomain.from_model(file)

    def delete(self, file_id: UUID):
        try:
            file = File.objects.get(pk=file_id)
        except File.DoesNotExist:
            raise FileNotFoundError(f"File with ID {file_id} not found")
        else:
            file.delete()

    def create_presigned_post(
        self,
        file_name: str,
        namespace: str,
        slug: str | None = None,
        max_size: int = 100 * 1024 * 1024,  # 100MB
        uploaded_by_id: NanoIdType | None = None,
        expiration: int | None = 3600,
        is_public: bool = False,
    ) -> tuple[FileDomain, dict]:
        s3_key = self._make_s3_file_path(
            file_name, namespace, uploaded_by_id=uploaded_by_id
        )
        conditions = [
            ["content-length-range", 0, max_size],
        ]
        fields = {}

        if is_public:
            conditions.append({"acl": "public-read"})  # type: ignore
            fields["acl"] = "public-read"

        post_url = self.storage.create_presigned_post(
            object_name=s3_key,
            expiration=expiration,
            conditions=conditions,
            fields=fields,
        )

        file_model = File.objects.create(
            id=uuid4(),
            file_name=file_name,
            s3_key=s3_key,
            slug=slug,
            namespace=namespace,
            uploaded_by_id=uploaded_by_id,
            is_public=is_public,
        )

        file = self.get_for_id(file_model.id)
        return file, post_url

    def bulk_create_presigned_post(
        self,
        files_names: list,
        namespace: str,
        max_size: int = 100 * 1024 * 1024,  # 100MB
        uploaded_by_id: NanoIdType | None = None,
        expiration: int | None = 3600,
        post_creation_hook: Callable[[FileDomain], None] | None = None,
    ) -> tuple[list[UploadUrlDomain], list[UUID]]:
        urls: list[UploadUrlDomain] = []
        files_ids: list[UUID] = []

        for file_name in files_names:
            conditions = [
                ["content-length-range", 0, max_size],
            ]

            post_url = self.storage.create_presigned_post(
                object_name=f"{namespace}/{file_name}",
                expiration=expiration,
                conditions=conditions,
                fields={},
            )
            urls.append(UploadUrlDomain(name=file_name, **post_url))

            file = File.objects.create(
                id=uuid4(),
                file_name=file_name,
                s3_key=f"{namespace}/{file_name}",
                namespace=namespace,
                uploaded_by_id=uploaded_by_id,
            )

            if post_creation_hook:
                post_creation_hook(FileDomain.from_model(file))

            files_ids.append(file.id)

        return urls, files_ids

    def _make_s3_file_path(
        self, file_name: str, namespace: str, uploaded_by_id: str | None = None
    ) -> str:
        """
        Default entropy for files stored in s3
        :param file_name:
        :return:
        """
        uploaded_by = uploaded_by_id or "system"
        # Prevent overwrites if we aren't using versioned S3
        increase_entropy = generate_custom_nanoid(size=6)
        return f"{uploaded_by}/{namespace}/{increase_entropy}-{file_name}"

    def upload(
        self,
        content: BytesIO,
        file_name: str,
        namespace: str,
        uploaded_by_id: NanoIdType | None = None,
        is_public: bool = False,
    ) -> FileDomain:
        file, presigned_post = self.create_presigned_post(
            file_name=file_name,
            uploaded_by_id=uploaded_by_id,
            namespace=namespace,
            max_size=1000 * 1024 * 1024,  # 1GB
            is_public=is_public,
        )
        files = {"file": (file_name, content.read())}

        response = self.storage.upload_from_presigned_post(presigned_post, files)

        if response.status_code != 204:
            self.logger.error(response.text)
            raise FileUploadFailed(f"Failed to upload - Status: {response.status_code}")

        self.logger.info(f"uploaded file key: {file.s3_key}")
        return file

    def get_signed_url_for_file_id(
        self,
        file_id: UUID,
        ttl_seconds: int | None = None,
        disposition: str | None = None,
        content_type: str | None = None,
    ) -> str | None:
        """
        Returns a signed url from the data store for the Document with no further
        permissions checks.
        :param file: The file
        :param ttl_seconds: The number of seconds the url is valid for. Default: 6 hours
        """
        try:
            file = File.objects.get(pk=file_id)
        except File.DoesNotExist:
            raise FileNotFoundError(f"File with ID {file_id} not found")
        else:
            return self.storage.generate_presigned_url(
                file.s3_key,
                expires_in=ttl_seconds,
                disposition=disposition,
                content_type=content_type,
            )

    def get_file_size(self, file_id: UUID) -> int:
        try:
            file = File.objects.get(pk=file_id)
        except File.DoesNotExist:
            raise FileNotFoundError(f"File with ID {file_id} not found")
        else:
            return self.storage.get_file_size(file.s3_key)

    def upload_from_url(
        self,
        url: str,
        file_name: str,
        namespace: str,
        uploaded_by_id: NanoIdType | None = None,
        is_public: bool = False,
    ) -> FileDomain:
        with requests.get(url, stream=True) as req_file:
            file = self.upload(
                content=BytesIO(req_file.content),
                file_name=file_name,
                uploaded_by_id=uploaded_by_id,
                namespace=namespace,
                is_public=is_public,
            )

        return file

    def get_file_by_slug(self, slug: str) -> FileDomain:
        try:
            file = File.objects.get(slug=slug)
        except File.DoesNotExist:
            raise FileNotFoundError(f"File with slug {slug} not found")
        else:
            return FileDomain.from_model(file)

    def delete_namespace(self, namespace: str):
        File.objects.filter(namespace__startswith=namespace).delete()
        self.storage.delete_by_prefix(prefix=namespace)

    def process_folder_changes(self, payload: dict) -> dict:
        return self.lambda_client.trigger_lambda(
            lambda_function_name=PROCESS_S3_CHANGES_LAMBDA, payload=payload
        )

    def get_files_by_namespace(self, namespace: str) -> list[FileDomain]:
        files = File.objects.filter(namespace=namespace)
        return [FileDomain.from_model(file) for file in files]

    def does_file_have_extension(self, file_id: UUID, extension: str) -> bool:
        file = self.get_for_id(file_id=file_id)
        if file.file_name:
            return file.file_name.lower().endswith(extension)

        return False

    def create_file(
        self,
        file_name: str,
        namespace: str,
        s3_key: str,
        uploaded_by_id: NanoIdType | None = None,
    ) -> FileDomain:
        file = File.objects.create(
            id=uuid4(),
            file_name=file_name,
            namespace=namespace,
            s3_key=s3_key,
            uploaded_by_id=uploaded_by_id,
        )
        return FileDomain.from_model(file)

    def delete_file(self, file_id: UUID) -> bool:
        file = self.get_for_id(file_id)
        self.storage.delete(file.s3_key)
        File.objects.filter(id=file_id).delete()
        return True
