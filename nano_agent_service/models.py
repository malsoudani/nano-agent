from django.db import models

from backend.common.models import BaseModel


class Invocation(BaseModel):
    prompt = models.TextField()
    mode = models.CharField(max_length=20, default="observe")
    judges = models.JSONField(default=list)
    resolution = models.CharField(max_length=50, default="pending")
    cache_key = models.CharField(max_length=255, unique=True)

    class Meta:
        db_table = "nano_agent_invocations"

    def __str__(self):
        return f"Invocation {self.id} - {self.resolution}"


class CachedResponse(models.Model):
    cache_key = models.CharField(max_length=255, unique=True, primary_key=True)
    agent_response = models.TextField()
    sentinel_summary = models.JSONField()
    resolution = models.CharField(max_length=50)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "nano_agent_cached_responses"

    def __str__(self):
        return f"Cache {self.cache_key}"
