import logging

from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response

from backend.common.identity.models import User
from backend.common.identity.service import IdentityService
from backend.common.impersonate.domains import UserImpersonationFilterSpecs
from backend.common.impersonate.service import ImpersonateService
from backend.common.pagination.parsing import parse_request_pagination_specs
from backend.common.views import BaseAPIView

logger = logging.getLogger(__name__)


class ImpersonateUserView(BaseAPIView):
    def get(self, request):
        if impersonation := ImpersonateService.factory().has_impersonation(
            request.user.id
        ):
            return Response(
                status=status.HTTP_200_OK,
                data=impersonation.to_dict(),
            )

        return Response(
            status=status.HTTP_200_OK,
            data={"message": "No ongoing impersonation."},
        )

    def post(self, request):
        impersonate_service = ImpersonateService.factory()

        try:
            user_id = request.data.get("user_id")
            reason = request.data.get("reason")
            impersonated_user = get_object_or_404(User, pk=user_id)
        except ValueError:
            logger.error(f"User does not exist, {user_id=}")
            raise Http404("Invalid value given.")
        else:
            if all(
                [
                    impersonate_service.check_allow_impersonate(request),
                    impersonate_service.check_allow_for_user(impersonated_user),
                ]
            ):
                impersonate_service.begin_user_impersonation(
                    impersonator=request.user,
                    impersonating=impersonated_user,
                    reason=reason,
                )
                return Response(
                    status=status.HTTP_200_OK,
                    data={"message": "Impersonate session has started."},
                )
            else:
                return Response(
                    status=status.HTTP_400_BAD_REQUEST,
                    data={"message": "Cannot start impersonate session."},
                )

    def delete(self, request):
        ImpersonateService.factory().end_user_impersonation(impersonator=request.user)
        return Response(
            status=status.HTTP_200_OK,
            data={"message": "Impersonate session has ended."},
        )


class ImpersonateUsersListView(BaseAPIView):
    def parse_request_filter_specs(self, request) -> UserImpersonationFilterSpecs:
        specs = request.data.get("filters", {})
        return UserImpersonationFilterSpecs(search_term=specs.get("search_term"))

    def post(self, request):
        users: dict = {}
        if ImpersonateService.factory().check_allow_impersonate(request):
            pagination_specs = parse_request_pagination_specs(request)
            filter_specs = self.parse_request_filter_specs(request)
            users = (
                IdentityService.factory()
                .list_users(pagination_specs, filter_specs)
                .to_dict()
            )

        return Response(status=status.HTTP_200_OK, data=users)
