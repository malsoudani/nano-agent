import logging

from django.utils.timezone import now

from backend.common.identity.models import User
from backend.common.impersonate.domains import ImpersonationInfoDomain
from backend.common.impersonate.models import Impersonation
from backend.common.nanoid import NanoIdType


class ImpersonateService:
    @classmethod
    def factory(cls):
        return cls()

    def __init__(self, logger: logging.Logger | None = None):
        self.logger = logger or logging.getLogger(__name__)

    def has_impersonation(self, user_id: NanoIdType) -> ImpersonationInfoDomain | None:
        try:
            impersonation = Impersonation.objects.get(
                impersonator=user_id, session_ended_at=None
            )
        except Impersonation.DoesNotExist:
            return None
        else:
            return ImpersonationInfoDomain.from_model(impersonation)

    def check_allow_impersonate(self, request) -> bool:
        if all(
            [
                request.user.is_superuser,
                request.user.is_staff,
                not self.has_impersonation(request.user.id),
            ]
        ):
            return True

        return False

    def check_allow_for_user(self, user: User) -> bool:
        return False if user.is_superuser or user.is_staff else True

    def begin_user_impersonation(self, **kwargs):
        impersonator = kwargs.get("impersonator")
        impersonating = kwargs.get("impersonating")
        reason = kwargs.get("reason")

        Impersonation.objects.create(
            impersonator=impersonator,
            impersonating=impersonating,
            session_started_at=now(),
            reason=reason,
        )

        self.logger.info(f"{impersonator} has started impersonating {impersonating}.")

    def end_user_impersonation(self, **kwargs):
        impersonator = kwargs.get("impersonator")

        try:
            impersonation = Impersonation.objects.get(
                impersonator=impersonator,
                session_ended_at__isnull=True,
            )
        except Impersonation.DoesNotExist:
            self.logger.debug(
                f"Unfinished impersonation could not be found for: {impersonator}"
            )
        except Impersonation.MultipleObjectsReturned:
            self.logger.info(
                f"Multiple unfinished impersonations matching: {impersonator}"
            )
        else:
            impersonation.session_ended_at = now()
            impersonation.save()
            self.logger.debug(
                f"{impersonator} has finished impersonating {impersonation.impersonating}."
            )
