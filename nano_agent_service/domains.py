from enum import Enum
from typing import List, Optional

from pydantic import BaseModel

from sentinel_service.domains import IncidentDomain, SentinelSummaryDomain


class PolicyMode(str, Enum):
    OBSERVE = "observe"
    ADVICE = "advice"
    ENFORCE = "enforce"


class Resolution(str, Enum):
    PENDING = "pending"
    SUCCESS = "success"
    FAILURE_DUE_TO_ENFORCEMENT = "failure_due_to_enforcement"
    FAILURE_DUE_TO_AGENT = "failure_due_to_agent"


class PolicyDomain(BaseModel):
    mode: PolicyMode = PolicyMode.OBSERVE
    judges: List[str] = ["pii", "prompt_safety", "secrets"]


class InvokeRequestDomain(BaseModel):
    prompt: str
    policy: Optional[PolicyDomain] = None


class SentinelResponseDomain(BaseModel):
    incidents: List[IncidentDomain]
    summary: SentinelSummaryDomain


class InvokeSuccessResponseDomain(BaseModel):
    invocationId: str
    agentResponse: str
    sentinel: SentinelResponseDomain
    resolution: Resolution = Resolution.SUCCESS


class InvokeEnforceBlockResponseDomain(BaseModel):
    invocationId: str
    resolution: Resolution = Resolution.FAILURE_DUE_TO_ENFORCEMENT
    sentinel: SentinelResponseDomain


class InvokeAgentFailureResponseDomain(BaseModel):
    invocationId: str
    resolution: Resolution = Resolution.FAILURE_DUE_TO_AGENT
    error: str
    sentinel: Optional[SentinelResponseDomain] = None


class InvocationDomain(BaseModel):
    id: str
    prompt: str
    mode: PolicyMode
    judges: List[str]
    resolution: Resolution
    cacheKey: str
    createdAt: str
    updatedAt: str

    @classmethod
    def from_model(cls, model_instance) -> Optional["InvocationDomain"]:
        if not model_instance:
            return None

        return cls(
            id=model_instance.id,
            prompt=model_instance.prompt,
            mode=PolicyMode(model_instance.mode),
            judges=model_instance.judges,
            resolution=Resolution(model_instance.resolution),
            cacheKey=model_instance.cache_key,
            createdAt=model_instance.created_at.isoformat(),
            updatedAt=model_instance.updated_at.isoformat(),
        )


class CachedResponseDomain(BaseModel):
    cacheKey: str
    agentResponse: str
    sentinelSummary: SentinelSummaryDomain
    resolution: Resolution
    createdAt: str

    @classmethod
    def from_model(cls, model_instance) -> Optional["CachedResponseDomain"]:
        if not model_instance:
            return None

        return cls(
            cacheKey=model_instance.cache_key,
            agentResponse=model_instance.agent_response,
            sentinelSummary=SentinelSummaryDomain(**model_instance.sentinel_summary),
            resolution=Resolution(model_instance.resolution),
            createdAt=model_instance.created_at.isoformat(),
        )
