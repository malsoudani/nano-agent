from rest_framework import status
from rest_framework.response import Response

from backend.common.views import PublicAPIView
from sentinel_service.domains import CheckRequestDomain
from sentinel_service.service import SentinelService


class CheckView(PublicAPIView):
    def __init__(self):
        super().__init__()
        self.sentinel_service = SentinelService.factory()

    def post(self, request):
        """POST /check endpoint"""
        try:
            # Validate request
            check_request = CheckRequestDomain(**request.data)

            # Process through sentinel service
            result = self.sentinel_service.check_policy(check_request)

            return Response(result.model_dump(), status=status.HTTP_200_OK)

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
