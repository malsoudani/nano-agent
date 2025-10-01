from rest_framework import status
from rest_framework.response import Response

from backend.common.exceptions import APIException
from backend.common.views import BaseAPIView
from nano_agent_service.domains import (
    InvokeAgentFailureResponseDomain,
    InvokeEnforceBlockResponseDomain,
    InvokeRequestDomain,
    InvokeSuccessResponseDomain,
)
from nano_agent_service.orchestrator import NanoAgentOrchestrator


class InvokeView(BaseAPIView):
    def __init__(self):
        super().__init__()
        self.orchestrator = NanoAgentOrchestrator.factory()

    def post(self, request):
        """POST /invoke endpoint"""
        try:
            # Validate request
            invoke_request = InvokeRequestDomain(**request.data)

            # Process through orchestrator
            result = self.orchestrator.invoke(invoke_request)

            # Return appropriate response based on result type
            if isinstance(result, InvokeEnforceBlockResponseDomain):
                return Response(
                    result.model_dump(), status=status.HTTP_422_UNPROCESSABLE_ENTITY
                )
            elif isinstance(result, InvokeAgentFailureResponseDomain):
                return Response(result.model_dump(), status=status.HTTP_502_BAD_GATEWAY)
            elif isinstance(result, InvokeSuccessResponseDomain):
                return Response(result.model_dump(), status=status.HTTP_200_OK)
            else:
                raise APIException("Unknown response type")

        except ValueError as e:
            return Response(
                {"error": "Validation error", "details": str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            return Response(
                {"error": "Internal server error", "details": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
