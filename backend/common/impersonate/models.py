from datetime import datetime, timedelta, timezone

from django.db import models

from backend.common.models import BaseModel
from backend.settings import IMPERSONATE_TIME_LIMIT


class Impersonation(BaseModel):
    impersonator = models.ForeignKey(
        "identity.User",
        on_delete=models.CASCADE,
        related_name="impersonations",
    )
    impersonating = models.ForeignKey(
        "identity.User",
        on_delete=models.CASCADE,
        related_name="impersonated_by",
    )
    session_started_at = models.DateTimeField(
        null=True,
        blank=True,
    )
    session_ended_at = models.DateTimeField(
        null=True,
        blank=True,
    )
    reason = models.CharField(max_length=256, null=False)

    @property
    def time_left(self):
        return timedelta(seconds=IMPERSONATE_TIME_LIMIT) - (
            datetime.now(timezone.utc) - self.session_started_at
        )


class ImpersonationLog(BaseModel):
    impersonation_session = models.ForeignKey(
        "Impersonation",
        on_delete=models.CASCADE,
        related_name="impersonation_activity_log",
    )
    request_data = models.JSONField()
