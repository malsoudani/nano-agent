from datetime import datetime
from uuid import UUID

from backend.common.base_domains import BaseDomain
from backend.common.integrations.s3.storage import S3Storage
from backend.common.nanoid import NanoIdType
from backend.settings import AWS_STORAGE_BUCKET_NAME


class FileDomain(BaseDomain):
    id: UUID
    namespace: str | None = None
    file_name: str | None = None
    s3_key: str | None = None
    uploaded_by_id: NanoIdType | None = None
    uploaded_datetime: datetime | None = None
    is_public: bool | None = None

    @property
    def url(self) -> str:
        if self.is_public:
            return f"https://{AWS_STORAGE_BUCKET_NAME}.s3.amazonaws.com/{self.s3_key}"
        else:
            return S3Storage.get_url_for_key(self.s3_key)

    @classmethod
    def from_model(cls, model_instance) -> "FileDomain":
        if not model_instance:
            raise ValueError("Model instance is required")

        return cls(
            id=model_instance.id,
            uploaded_by_id=model_instance.uploaded_by_id,
            file_name=model_instance.file_name,
            namespace=model_instance.namespace,
            s3_key=model_instance.s3_key,
            is_public=model_instance.is_public,
            uploaded_datetime=model_instance.created_at,
        )

    def to_dict(self):
        return {
            **self.model_dump(),
            "url": self.url,
        }


class UploadUrlFieldsDomain(BaseDomain):
    key: str
    AWSAccessKeyId: str
    policy: str
    signature: str


class UploadUrlDomain(BaseDomain):
    name: str
    url: str
    fields: UploadUrlFieldsDomain

    def to_dict(self):
        return {
            self.name: {
                "url": str(self.url),
                "fields": self.fields.model_dump(),
            }
        }
