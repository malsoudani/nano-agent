import logging
from datetime import datetime, timedelta, timezone

from backend.common.identity.models import User
from backend.common.impersonate.models import Impersonation, ImpersonationLog
from backend.common.impersonate.service import ImpersonateService
from backend.common.nanoid import NanoIdType
from backend.settings import IMPERSONATE_TIME_LIMIT

logger = logging.getLogger(__name__)


def is_impersonating(
    request, user_id: NanoIdType
) -> tuple[User, NanoIdType] | tuple[None, None]:
    try:
        impersonation = Impersonation.objects.get(
            impersonator=user_id, session_ended_at=None
        )
    except Impersonation.DoesNotExist:
        return None, None
    else:
        if datetime.now(timezone.utc) - impersonation.session_started_at > timedelta(
            seconds=IMPERSONATE_TIME_LIMIT
        ):
            ImpersonateService.factory().end_user_impersonation(
                impersonator=request.user
            )
            return None, None

        return impersonation.impersonating, impersonation.id


def login_end_impersonation(user: User) -> None:
    try:
        Impersonation.objects.get(impersonator=user.id, session_ended_at=None)
    except Impersonation.DoesNotExist:
        return None
    else:
        ImpersonateService.factory().end_user_impersonation(impersonator=user)
        return None


def log_impersonation(impersonate_id: NanoIdType, request_data: dict) -> None:
    impersonation = Impersonation.objects.get(id=impersonate_id)

    ImpersonationLog.objects.create(
        impersonation_session=impersonation, request_data=request_data
    )
