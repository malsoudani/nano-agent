from datetime import datetime, timedelta

from backend.common.base_domains import BaseDomain


class ImpersonationInfoDomain(BaseDomain):
    impersonating: str
    session_started_at: datetime
    time_left: timedelta

    @classmethod
    def from_model(cls, model):
        return cls(
            impersonating=model.impersonating.email,
            session_started_at=model.session_started_at,
            time_left=model.time_left,
        )


class UserFilterSpecs(BaseDomain):
    search_term: str | None = None
    is_active: bool | None = None
    is_staff: bool | None = None
    is_superuser: bool | None = None


class UserImpersonationFilterSpecs(UserFilterSpecs):
    is_active: bool = True
    is_staff: bool = False
    is_superuser: bool = False
