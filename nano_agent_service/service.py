import hashlib
from typing import Optional, Protocol

from backend.common.nanoid import NanoId
from nano_agent_service.domains import (
    CachedResponseDomain,
    InvocationDomain,
    PolicyMode,
    Resolution,
)
from nano_agent_service.models import CachedResponse, Invocation


class ICacheService(Protocol):
    def generate_cache_key(
        self, prompt: str, mode: PolicyMode, judges: list[str]
    ) -> str: ...

    def get_cached_response(self, cache_key: str) -> Optional[CachedResponseDomain]: ...

    def cache_response(
        self,
        cache_key: str,
        agent_response: str,
        sentinel_summary: dict,
        resolution: Resolution,
    ) -> None: ...


class CacheService:
    @classmethod
    def factory(cls):
        return cls()

    def generate_cache_key(
        self, prompt: str, mode: PolicyMode, judges: list[str]
    ) -> str:
        """Generate cache key from prompt, mode, and sorted judges"""
        sorted_judges = sorted(judges)
        cache_input = f"{prompt}{mode.value}{''.join(sorted_judges)}"
        return hashlib.sha256(cache_input.encode()).hexdigest()

    def get_cached_response(self, cache_key: str) -> Optional[CachedResponseDomain]:
        """Get cached response if exists and valid"""
        try:
            cached = CachedResponse.objects.get(cache_key=cache_key)
            # Only return cache if not agent failure
            if cached.resolution != Resolution.FAILURE_DUE_TO_AGENT.value:
                return CachedResponseDomain.from_model(cached)
        except CachedResponse.DoesNotExist:
            pass
        return None

    def cache_response(
        self,
        cache_key: str,
        agent_response: str,
        sentinel_summary: dict,
        resolution: Resolution,
    ) -> None:
        """Cache successful agent responses only"""
        if resolution == Resolution.SUCCESS:
            CachedResponse.objects.update_or_create(
                cache_key=cache_key,
                defaults={
                    "agent_response": agent_response,
                    "sentinel_summary": sentinel_summary,
                    "resolution": resolution.value,
                },
            )


class InvocationService:
    def __init__(self, cache_service: ICacheService):
        self.cache_service = cache_service

    @classmethod
    def factory(cls):
        return cls(cache_service=CacheService.factory())

    def create_invocation(
        self, prompt: str, mode: PolicyMode, judges: list[str]
    ) -> InvocationDomain:
        """Create new invocation with cache key"""
        cache_key = self.cache_service.generate_cache_key(prompt, mode, judges)

        invocation, created = Invocation.objects.get_or_create(
            cache_key=cache_key,
            defaults={
                "id": NanoId.gen(),
                "prompt": prompt,
                "mode": mode.value,
                "judges": judges,
                "resolution": Resolution.PENDING.value,
            },
        )

        return InvocationDomain.from_model(invocation)

    def update_invocation_resolution(
        self, invocation_id: str, resolution: Resolution
    ) -> InvocationDomain:
        """Update invocation resolution"""
        invocation = Invocation.objects.get(id=invocation_id)
        invocation.resolution = resolution.value
        invocation.save()

        return InvocationDomain.from_model(invocation)

    def get_invocation(self, invocation_id: str) -> Optional[InvocationDomain]:
        """Get invocation by ID"""
        try:
            invocation = Invocation.objects.get(id=invocation_id)
            return InvocationDomain.from_model(invocation)
        except Invocation.DoesNotExist:
            return None
