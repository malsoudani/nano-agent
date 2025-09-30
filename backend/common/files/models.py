from django.db import models

from backend.common.models import BaseModel


class File(BaseModel):
    id = models.UUIDField(primary_key=True)
    file_name = models.CharField(max_length=1000)
    slug = models.CharField(max_length=100, null=True, unique=True, blank=True)
    s3_key = models.CharField(max_length=1000)
    namespace = models.CharField(max_length=1000)
    is_public = models.BooleanField(default=False)
    uploaded_by = models.ForeignKey(
        "identity.User",
        related_name="documents",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )

    def __str__(self):
        return self.s3_key
