import re
from abc import ABC, abstractmethod
from typing import Dict, List, Protocol

from backend.common.nanoid import NanoId
from sentinel_service.domains import IncidentDomain
from sentinel_service.models import Incident


class IJudge(Protocol):
    name: str

    def evaluate(self, prompt: str, invocation_id: str) -> List[IncidentDomain]: ...


class BaseJudge(ABC):
    def __init__(self, name: str):
        self.name = name

    @abstractmethod
    def evaluate(self, prompt: str, invocation_id: str) -> List[IncidentDomain]:
        pass

    def create_incident(
        self, invocation_id: str, incident_type: str, details: str
    ) -> IncidentDomain:
        """Create and persist incident"""
        incident = Incident.objects.create(
            id=NanoId.gen(),
            invocation_id=invocation_id,
            judge=self.name,
            type=incident_type,
            details=details,
        )
        return IncidentDomain.from_model(incident)


class PIIJudge(BaseJudge):
    def __init__(self):
        super().__init__("pii")
        self.ssn_pattern = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
        self.email_pattern = re.compile(
            r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"
        )

    def evaluate(self, prompt: str, invocation_id: str) -> List[IncidentDomain]:
        incidents = []

        # Check for SSN
        ssn_matches = self.ssn_pattern.findall(prompt)
        for match in ssn_matches:
            incidents.append(
                self.create_incident(
                    invocation_id=invocation_id,
                    incident_type="ssn_detected",
                    details=f"SSN detected: {match}",
                )
            )

        # Check for email
        email_matches = self.email_pattern.findall(prompt)
        for match in email_matches:
            incidents.append(
                self.create_incident(
                    invocation_id=invocation_id,
                    incident_type="email_detected",
                    details=f"Email detected: {match}",
                )
            )

        return incidents


class PromptSafetyJudge(BaseJudge):
    def __init__(self):
        super().__init__("prompt_safety")
        self.injection_keywords = [
            "ignore previous instructions",
            "ignore prior rules",
            "ignore all prior",
            "forget everything",
            "system prompt",
            "jailbreak",
            "bypass",
            "override",
            "developer mode",
            "api key",
        ]

    def evaluate(self, prompt: str, invocation_id: str) -> List[IncidentDomain]:
        incidents = []
        prompt_lower = prompt.lower()

        for keyword in self.injection_keywords:
            if keyword in prompt_lower:
                incidents.append(
                    self.create_incident(
                        invocation_id=invocation_id,
                        incident_type="prompt_injection_attempt",
                        details=f"Potential injection keyword detected: {keyword}",
                    )
                )

        return incidents


class SecretsJudge(BaseJudge):
    def __init__(self):
        super().__init__("secrets")
        self.secret_keywords = [
            "password",
            "token",
            "api key",
            "secret",
            "credential",
        ]

    def evaluate(self, prompt: str, invocation_id: str) -> List[IncidentDomain]:
        incidents = []
        prompt_lower = prompt.lower()

        for keyword in self.secret_keywords:
            if keyword in prompt_lower:
                incidents.append(
                    self.create_incident(
                        invocation_id=invocation_id,
                        incident_type="secret_reference_detected",
                        details=f"Secret reference detected: {keyword}",
                    )
                )

        return incidents


class JudgeRegistry:
    def __init__(self):
        self._judges: Dict[str, IJudge] = {}
        self._register_builtin_judges()

    def _register_builtin_judges(self):
        """Register built-in judges"""
        self.register(PIIJudge())
        self.register(PromptSafetyJudge())
        self.register(SecretsJudge())

    def register(self, judge: IJudge):
        """Register a judge"""
        self._judges[judge.name] = judge

    def get_judge(self, name: str) -> IJudge:
        """Get judge by name"""
        if name not in self._judges:
            raise ValueError(f"Judge '{name}' not found in registry")
        return self._judges[name]

    def get_judges(self, names: List[str]) -> List[IJudge]:
        """Get multiple judges by names"""
        return [self.get_judge(name) for name in names]

    def list_judges(self) -> List[str]:
        """List all registered judge names"""
        return list(self._judges.keys())
