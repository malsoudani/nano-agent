from rest_framework.response import Response
from rest_framework.views import APIView as _DRFAPIView
from sentry_sdk import Scope

from backend.common.exceptions import APIException
from backend.common.impersonate.helpers import is_impersonating, log_impersonation
from backend.common.nanoid import NanoIdType
from backend.settings import IMPERSONATE_EXEMPT_ENDPOINTS

# Helpful to have this next to views
APIException = APIException


class BaseAPIView(_DRFAPIView):
    def initial(self, request, *args, **kwargs):
        if not any(path in request.path for path in IMPERSONATE_EXEMPT_ENDPOINTS):
            if user := request.user.id if request.user.is_authenticated else None:
                impersonating, impersonation_id = is_impersonating(
                    request, NanoIdType(user)
                )
                if impersonating:
                    request.impersonated_by = user
                    request.user = impersonating
                    self.impersonate_log(request, impersonation_id)

        super().initial(request, *args, **kwargs)

    def impersonate_log(self, request, impersonation_id: NanoIdType) -> None:
        request_data: dict = {
            "endpoint": request.path,
            "query_params": str(request.query_params),
            "body": request.data,
        }

        log_impersonation(impersonation_id, request_data)


class PublicAPIView(_DRFAPIView):
    authentication_classes = ()
    permission_classes = ()


class APIStatusUrlView(PublicAPIView):
    def get(self, request):
        # This is for skipping Sentry sampling
        scope = Scope.get_current_scope()
        if scope.transaction:
            scope.transaction.sampled = False

        response = "PK all day!!!"

        return Response(response, content_type="text/html; charset=utf-8")
