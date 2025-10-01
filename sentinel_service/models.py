from django.db import models

from backend.common.models import BaseModel


class Incident(BaseModel):
    invocation_id = models.CharField(max_length=255)
    judge = models.CharField(max_length=100)
    type = models.CharField(max_length=100)
    details = models.TextField()

    class Meta:
        db_table = "sentinel_incidents"
        indexes = [
            models.Index(fields=["invocation_id"]),
            models.Index(fields=["judge"]),
        ]

    def __str__(self):
        return f"Incident {self.id} - {self.judge}: {self.type}"
