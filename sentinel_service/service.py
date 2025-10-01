from collections import defaultdict
from typing import List

from sentinel_service.domains import (
    CheckRequestDomain,
    CheckResponseDomain,
    IncidentDomain,
    SentinelSummaryDomain,
)
from sentinel_service.judges import JudgeRegistry


class SentinelService:
    def __init__(self, judge_registry: JudgeRegistry):
        self.judge_registry = judge_registry

    @classmethod
    def factory(cls):
        return cls(judge_registry=JudgeRegistry())

    def check_policy(self, request: CheckRequestDomain) -> CheckResponseDomain:
        """
        Main policy check logic

        Stateless per request - only persists incidents for audit
        """
        all_incidents: List[IncidentDomain] = []
        counts_by_judge = defaultdict(int)

        # Execute all requested judges
        judges = self.judge_registry.get_judges(request.judges)

        for judge in judges:
            incidents = judge.evaluate(request.prompt, request.invocationId)
            all_incidents.extend(incidents)
            counts_by_judge[judge.name] += len(incidents)

        # Determine if findings should block based on mode
        has_blocking_findings = self._should_block(request.mode, all_incidents)

        # Build summary
        summary = SentinelSummaryDomain(
            countsByJudge=dict(counts_by_judge), mode=request.mode
        )

        return CheckResponseDomain(
            incidents=all_incidents,
            hasBlockingFindings=has_blocking_findings,
            summary=summary,
        )

    def _should_block(self, mode: str, incidents: List[IncidentDomain]) -> bool:
        """
        Determine if policy should block based on mode and incidents

        - observe: never blocks
        - advice: never blocks
        - enforce: blocks if any incidents present
        """
        if mode == "enforce" and len(incidents) > 0:
            return True
        return False
