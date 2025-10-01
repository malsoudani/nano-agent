from typing import List

from pydantic import BaseModel


class CheckRequestDomain(BaseModel):
    invocationId: str
    prompt: str
    mode: str
    judges: List[str]


class IncidentDomain(BaseModel):
    id: str
    invocationId: str
    judge: str
    type: str
    details: str
    createdAt: str

    @classmethod
    def from_model(cls, model_instance) -> "IncidentDomain":
        return cls(
            id=model_instance.id,
            invocationId=model_instance.invocation_id,
            judge=model_instance.judge,
            type=model_instance.type,
            details=model_instance.details,
            createdAt=model_instance.created_at.isoformat(),
        )


class SentinelSummaryDomain(BaseModel):
    countsByJudge: dict[str, int]
    mode: str


class CheckResponseDomain(BaseModel):
    incidents: List[IncidentDomain]
    hasBlockingFindings: bool
    summary: SentinelSummaryDomain
