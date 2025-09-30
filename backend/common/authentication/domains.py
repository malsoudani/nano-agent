from rest_framework_simplejwt.tokens import RefreshToken

from backend.common.base_domains import BaseDomain
from backend.common.identity.domains import IdentityDomain
from backend.common.impersonate.helpers import login_end_impersonation
from backend.common.nanoid import NanoIdType


class UserAuthenticationDomain(BaseDomain):
    user_id: NanoIdType
    refresh: str
    access: str

    @classmethod
    def from_identity(cls, user: IdentityDomain) -> "UserAuthenticationDomain":
        # simple-jwt requires user instance which is why this is necessary
        from backend.common.identity.models import User

        user = User.objects.get(id=user.id)
        refresh = RefreshToken.for_user(user)

        login_end_impersonation(user)

        return cls(
            user_id=user.id,
            refresh=str(refresh),
            access=str(refresh.access_token),
        )
