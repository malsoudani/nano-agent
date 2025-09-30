import logging
import random

from django.contrib.auth.tokens import default_token_generator
from django.db import transaction
from django.utils import timezone

from backend import settings
from backend.common.authentication.domains import UserAuthenticationDomain
from backend.common.authentication.models import AuthCodeChallenge
from backend.common.authentication.utils import (
    generate_auth_challenge_url,
    generate_auth_code_challenge_url,
)
from backend.common.exceptions import InternalException
from backend.common.identity.models import User
from backend.common.identity.service import IdentityService
from backend.common.integrations.twilio.service import TwilioService

# from backend.common.mailer.emails.auth_challenge_email import AuthChallengeEmail
from backend.common.nanoid import NanoId, NanoIdType

logger = logging.getLogger(__name__)


class AuthChallengeCreationFailed(InternalException): ...


class AuthChallengeFailed(InternalException): ...


class AuthChallengeCodeIncorrect(AuthChallengeFailed):
    """
    Use when the code doesn't match the expected value
    """

    ...


class AuthChallengeExpired(AuthChallengeFailed):
    """
    Use when the challenge is expired
    """

    ...


class AuthChallengeTooManyAttempts(AuthChallengeFailed):
    """
    Use when the user has tried too many times
    """

    ...


class InvalidAuthChallenge(AuthChallengeFailed):
    """
    Use when the challenge id provided is invalid
    """

    ...


class AuthenticationService:
    MAX_ATTEMPTS = 3

    def __init__(
        self,
        identity_service: IdentityService,
        sms_service: TwilioService,
    ):
        self._identity_service = identity_service
        self._sms_service = sms_service

    @classmethod
    def factory(cls) -> "AuthenticationService":
        return cls(
            identity_service=IdentityService.factory(),
            sms_service=TwilioService.factory(),
        )

    def create_email_challenge(self, email, redirect_on_login: str | None) -> str:
        # @TODO the hash formula uses User we can change later
        # user = self._identity_service.get_by_email(email)
        from backend.common.identity.models import User

        user = User.objects.get(email__iexact=email.strip())

        if not user.is_active:
            raise AuthChallengeCreationFailed("can not send email to user")

        url = generate_auth_challenge_url(user, redirect_on_login=redirect_on_login)

        self._deactivate_previous_attempts_for_user(user_id=user.id)
        auth_pc = AuthCodeChallenge(
            id=NanoId.gen(),
            user_id=user.id,
            code=self._generate_challenge_code(),
            is_active=True,
            expires_at=timezone.now() + timezone.timedelta(minutes=5),
        )
        auth_pc.save()

        pc_url = generate_auth_code_challenge_url(
            auth_pc, redirect_on_login=redirect_on_login
        )

        if settings.SENDGRID_MOCK_CLIENT:
            import pprint

            pprint.pprint(
                {
                    "auth_challenge_url": url,
                    "auth_otp_challenge_url": pc_url,
                    "auth_otp": auth_pc.code,
                }
            )

        # AuthChallengeEmail.send(
        #     recipients=[user.email],
        #     context={
        #         "auth_challenge_url": url,
        #         "auth_otp_challenge_url": pc_url,
        #         "auth_otp": auth_pc.code,
        #     },
        # )

        return url

    def auth_user_email_challenge(self, user_id, token) -> UserAuthenticationDomain:
        # @TODO the hash formula uses User we can change later
        # user = self._identity_service.get_by_email(email)
        from backend.common.identity.models import User

        user = User.objects.get(id=user_id)

        if default_token_generator.check_token(user, token):
            if not user.is_active:
                raise AuthChallengeFailed("inactive user")
                # user = self._identity_service.make_user_active(user_id=user_id)

            return UserAuthenticationDomain.from_identity(user)

        raise AuthChallengeFailed("invalid token")

    def activate_user(self, user_id: NanoIdType):

        self._identity_service.make_user_active(user_id=user_id)

    def create_phone_challenge(self, phone: str) -> AuthCodeChallenge:
        user = self._identity_service.get_by_phone(phone=phone)

        self._deactivate_previous_attempts_for_user(user.id)

        auth_pc = AuthCodeChallenge(
            id=NanoId.gen(),
            user_id=user.id,
            code=self._generate_challenge_code(),
            is_active=True,
            expires_at=timezone.now() + timezone.timedelta(minutes=5),
        )
        auth_pc.save()

        # Only send if contract succeeds
        def sms_send():
            return self._sms_service.send_sms_message(
                to_number=user.phone,
                text=f"{auth_pc.code} is your Fenix authentication code.\n@fnx.codes #{auth_pc.code}",
            )

        transaction.on_commit(sms_send)

        return auth_pc

    def _deactivate_previous_attempts_for_user(self, user_id: NanoIdType):
        deactivated_count = AuthCodeChallenge.objects.filter(user_id=user_id).update(
            is_active=False
        )
        logger.info(f"{deactivated_count} challenges deactivated")

    def _generate_challenge_code(self, length: int = 6) -> str:
        min = pow(10, length - 1)
        max = pow(10, length) - 1
        return str(random.randint(min, max))

    def auth_user_code_challenge(
        self, challenge_id: NanoIdType, code: str
    ) -> UserAuthenticationDomain:
        try:
            user_id = AuthCodeChallenge.objects.values_list("user_id", flat=True).get(
                id=challenge_id, is_active=True
            )
        except AuthCodeChallenge.DoesNotExist:
            raise InvalidAuthChallenge("Challenge does not exists")

        user = self._identity_service.get_by_id(user_id=user_id)
        auth_pc = AuthCodeChallenge.objects.get(user_id=user_id, is_active=True)
        auth_pc.num_attempts += 1
        auth_pc.save()

        if auth_pc.num_attempts > self.MAX_ATTEMPTS:
            self.create_email_challenge(user.email, redirect_on_login=None)
            raise AuthChallengeTooManyAttempts("Too many attempts")

        is_expired = timezone.now() > auth_pc.expires_at
        if is_expired:
            self.create_email_challenge(user.email, redirect_on_login=None)
            raise AuthChallengeExpired("Expired challenge")

        is_correct = auth_pc.code == int(code)
        if is_correct:
            if not user.is_active:
                user = self._identity_service.make_user_active(user_id=user_id)
            # Make this obsolete
            AuthCodeChallenge.objects.filter(user_id=user_id).update(is_active=False)

            user_auth_domain = UserAuthenticationDomain.from_identity(user)

            # set the last login of the user
            user_model = User.objects.get(id=user_id)
            user_model.last_login = timezone.now()
            user_model.save(update_fields=["last_login"])

            return user_auth_domain
        else:
            raise AuthChallengeCodeIncorrect("Incorrect challenge")

    def flush_expired_tokens(self):
        # Delete any blacklisted tokens which should be run periodically
        from rest_framework_simplejwt.token_blacklist.models import OutstandingToken
        from rest_framework_simplejwt.utils import aware_utcnow

        OutstandingToken.objects.filter(expires_at__lte=aware_utcnow()).delete()
