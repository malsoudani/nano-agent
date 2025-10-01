import logging
import time
from typing import Protocol

from backend.common.integrations.openai.service import OpenAIService
from nano_agent_service.domains import (
    InvokeAgentFailureResponseDomain,
    InvokeEnforceBlockResponseDomain,
    InvokeRequestDomain,
    InvokeSuccessResponseDomain,
    PolicyDomain,
    PolicyMode,
    Resolution,
    SentinelResponseDomain,
)
from nano_agent_service.fallback_client import EnhancedFallbackLLMClient
from nano_agent_service.service import ICacheService, InvocationService
from sentinel_service.domains import CheckRequestDomain, CheckResponseDomain
from sentinel_service.service import SentinelService


class ISentinelService(Protocol):
    def check_policy(self, request: CheckRequestDomain) -> CheckResponseDomain: ...


class ILLMClient(Protocol):
    def generate_response(self, prompt: str) -> str: ...


class MockLLMClient:
    """Mock LLM client for testing"""

    def generate_response(self, prompt: str) -> str:
        """Generate mock response"""
        return f"Mock response for: {prompt[:50]}..."


class NanoAgentOrchestrator:
    def __init__(
        self,
        invocation_service: InvocationService,
        sentinel_service: ISentinelService,
        llm_client: ILLMClient,
        cache_service: ICacheService,
        fallback_client: ILLMClient,
    ):
        self.invocation_service = invocation_service
        self.sentinel_service = sentinel_service
        self.llm_client = llm_client
        self.cache_service = cache_service
        self.fallback_client = fallback_client
        self.logger = logging.getLogger(__name__)

    @classmethod
    def factory(cls):
        invocation_service = InvocationService.factory()
        return cls(
            invocation_service=invocation_service,
            sentinel_service=SentinelService.factory(),
            llm_client=OpenAIService.factory(),
            cache_service=invocation_service.cache_service,
            fallback_client=EnhancedFallbackLLMClient(),
        )

    def invoke(self, request: InvokeRequestDomain):
        """Main invoke logic with caching and policy enforcement"""
        start_time = time.time()

        # Apply defaults
        policy = request.policy or PolicyDomain()

        # Create invocation for audit (trace_id = invocation.id)
        invocation = self.invocation_service.create_invocation(
            prompt=request.prompt, mode=policy.mode, judges=policy.judges
        )

        trace_id = invocation.id

        # Log request start
        self.logger.info(
            f"REQUEST_START trace_id={trace_id} "
            f"mode={policy.mode.value} judges={','.join(policy.judges)}"
        )

        try:
            # Check cache first
            cached_response = self.cache_service.get_cached_response(
                invocation.cacheKey
            )
            if cached_response:
                elapsed_ms = int((time.time() - start_time) * 1000)
                self.logger.info(
                    f"CACHE_HIT trace_id={trace_id} "
                    f"latency_ms={elapsed_ms} vendor_status=cached"
                )
                return InvokeSuccessResponseDomain(
                    invocationId=invocation.id,
                    agentResponse=cached_response.agentResponse,
                    sentinel=SentinelResponseDomain(
                        incidents=[],  # Could store incidents in cache if needed
                        summary=cached_response.sentinelSummary,
                    ),
                )

            # Call sentinel service
            check_request = CheckRequestDomain(
                invocationId=invocation.id,
                prompt=request.prompt,
                mode=policy.mode.value,
                judges=policy.judges,
            )
            sentinel_response = self.sentinel_service.check_policy(check_request)

            # Log sentinel analysis results
            incident_count = len(sentinel_response.incidents)
            has_incidents = incident_count > 0
            incident_types = [inc.type for inc in sentinel_response.incidents]

            self.logger.info(
                f"SENTINEL_ANALYSIS trace_id={trace_id} "
                f"incident_count={incident_count} "
                f"has_blocking_findings={sentinel_response.hasBlockingFindings} "
                f"incident_types={','.join(incident_types) if incident_types else 'none'}"
            )

            # Check if enforcement should block - use fallback if blocked
            if (
                policy.mode == PolicyMode.ENFORCE
                and sentinel_response.hasBlockingFindings
            ):
                # Try fallback for policy-blocked content
                self.logger.info(
                    f"POLICY_ENFORCEMENT trace_id={trace_id} "
                    f"action=fallback_attempt reason=policy_block"
                )
                try:
                    if hasattr(
                        self.fallback_client, "generate_policy_blocked_response"
                    ):
                        fallback_response = (
                            self.fallback_client.generate_policy_blocked_response(
                                request.prompt
                            )
                        )
                    else:
                        fallback_response = self.fallback_client.generate_response(
                            request.prompt
                        )

                    # Update invocation as success (fallback handled the policy block)
                    self.invocation_service.update_invocation_resolution(
                        invocation.id, Resolution.SUCCESS
                    )

                    elapsed_ms = int((time.time() - start_time) * 1000)
                    self.logger.info(
                        f"REQUEST_COMPLETE trace_id={trace_id} "
                        f"resolution=success vendor_status=fallback "
                        f"latency_ms={elapsed_ms}"
                    )

                    return InvokeSuccessResponseDomain(
                        invocationId=invocation.id,
                        agentResponse=f"[FALLBACK] {fallback_response}",
                        sentinel=SentinelResponseDomain(
                            incidents=sentinel_response.incidents,
                            summary=sentinel_response.summary,
                        ),
                    )

                except Exception:
                    # If fallback also fails, return the original enforcement block
                    self.invocation_service.update_invocation_resolution(
                        invocation.id, Resolution.FAILURE_DUE_TO_ENFORCEMENT
                    )

                    return InvokeEnforceBlockResponseDomain(
                        invocationId=invocation.id,
                        sentinel=SentinelResponseDomain(
                            incidents=sentinel_response.incidents,
                            summary=sentinel_response.summary,
                        ),
                    )

            # Call LLM
            self.logger.info(f"LLM_CALL trace_id={trace_id} provider=primary")
            try:
                agent_response = self.llm_client.generate_response(request.prompt)

                # Update invocation and cache
                self.invocation_service.update_invocation_resolution(
                    invocation.id, Resolution.SUCCESS
                )

                self.cache_service.cache_response(
                    cache_key=invocation.cacheKey,
                    agent_response=agent_response,
                    sentinel_summary=sentinel_response.summary.model_dump(),
                    resolution=Resolution.SUCCESS,
                )

                elapsed_ms = int((time.time() - start_time) * 1000)
                self.logger.info(
                    f"REQUEST_COMPLETE trace_id={trace_id} "
                    f"resolution=success vendor_status=200 "
                    f"latency_ms={elapsed_ms}"
                )

                return InvokeSuccessResponseDomain(
                    invocationId=invocation.id,
                    agentResponse=agent_response,
                    sentinel=SentinelResponseDomain(
                        incidents=[],  # Convert from sentinel to nano domains if needed
                        summary=sentinel_response.summary,
                    ),
                )

            except Exception as e:
                # Check if this is a 5xx error or connection issue - try fallback
                error_str = str(e).lower()
                is_5xx_or_connection = any(
                    keyword in error_str
                    for keyword in [
                        "5",
                        "server error",
                        "connection",
                        "timeout",
                        "unavailable",
                    ]
                )

                if is_5xx_or_connection:
                    self.logger.info(
                        f"LLM_FAILURE trace_id={trace_id} "
                        f"vendor_status=5xx_or_connection fallback_attempt=true"
                    )
                    try:
                        # Try fallback for service failures
                        fallback_response = self.fallback_client.generate_response(
                            request.prompt
                        )

                        # Update invocation as success (fallback handled the failure)
                        self.invocation_service.update_invocation_resolution(
                            invocation.id, Resolution.SUCCESS
                        )

                        elapsed_ms = int((time.time() - start_time) * 1000)
                        self.logger.info(
                            f"REQUEST_COMPLETE trace_id={trace_id} "
                            f"resolution=success vendor_status=fallback "
                            f"latency_ms={elapsed_ms}"
                        )

                        return InvokeSuccessResponseDomain(
                            invocationId=invocation.id,
                            agentResponse=f"[FALLBACK] {fallback_response}",
                            sentinel=SentinelResponseDomain(
                                incidents=sentinel_response.incidents,
                                summary=sentinel_response.summary,
                            ),
                        )
                    except Exception:
                        self.logger.warning(
                            f"FALLBACK_FAILED trace_id={trace_id} "
                            f"continuing_to_error_response=true"
                        )

                # Agent failure - include sentinel warnings
                self.invocation_service.update_invocation_resolution(
                    invocation.id, Resolution.FAILURE_DUE_TO_AGENT
                )

                elapsed_ms = int((time.time() - start_time) * 1000)
                self.logger.error(
                    f"REQUEST_COMPLETE trace_id={trace_id} "
                    f"resolution=failure_due_to_agent vendor_status=error "
                    f"latency_ms={elapsed_ms} error={str(e)[:100]}"
                )

                return InvokeAgentFailureResponseDomain(
                    invocationId=invocation.id,
                    error=str(e),
                    sentinel=SentinelResponseDomain(
                        incidents=sentinel_response.incidents,
                        summary=sentinel_response.summary,
                    ),
                )

        except Exception as e:
            # Service failure - try to include sentinel data if available
            self.invocation_service.update_invocation_resolution(
                invocation.id, Resolution.FAILURE_DUE_TO_AGENT
            )

            # Try to get sentinel response if the error happened after sentinel check
            sentinel_data = None
            try:
                check_request = CheckRequestDomain(
                    invocationId=invocation.id,
                    prompt=request.prompt,
                    mode=policy.mode.value,
                    judges=policy.judges,
                )
                sentinel_response = self.sentinel_service.check_policy(check_request)
                sentinel_data = SentinelResponseDomain(
                    incidents=sentinel_response.incidents,
                    summary=sentinel_response.summary,
                )
            except:
                pass  # If sentinel also fails, just return without it

            return InvokeAgentFailureResponseDomain(
                invocationId=invocation.id,
                error=f"Service error: {str(e)}",
                sentinel=sentinel_data,
            )
