from django.contrib.auth import get_user_model
from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone
from django.utils.http import urlsafe_base64_decode
from rest_framework import status
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenRefreshView

from backend.common.authentication.service import (
    AuthChallengeCodeIncorrect,
    AuthChallengeCreationFailed,
    AuthChallengeExpired,
    AuthChallengeFailed,
    AuthChallengeTooManyAttempts,
    AuthenticationService,
    InvalidAuthChallenge,
)
from backend.common.rest_framework import non_atomic_view
from backend.common.utils import slugify_phone_number
from backend.common.views import APIException, PublicAPIView

TokenRefreshView = TokenRefreshView


class GenerateEmailAuthView(PublicAPIView):
    def post(self, request):
        User = get_user_model()
        email = request.data["email"]
        redirect = request.data.get("redirect_on_login")
        try:
            auth_service = AuthenticationService.factory()
            auth_service.create_email_challenge(email, redirect_on_login=redirect)
        except User.DoesNotExist:
            raise APIException(message=f"No user found for email {email}")

        except AuthChallengeCreationFailed as e:
            raise APIException(message=e.message)

        return Response(status=status.HTTP_201_CREATED)


class AuthenticateEmailView(PublicAPIView):
    def get(self, request, uidb64, token):
        try:
            User = get_user_model()
            user_id = urlsafe_base64_decode(uidb64).decode("utf-8")
            user = User.objects.get(id=user_id)
        except ObjectDoesNotExist:
            raise APIException(message="No user found")

        try:
            # Auth
            auth_service = AuthenticationService.factory()
            user_auth_domain = auth_service.auth_user_email_challenge(
                user_id=user_id, token=token
            )
        except AuthChallengeFailed:
            raise APIException(message="Invalid link for authentication")

        # Ensure token can't be reused
        user.last_login = timezone.now()
        user.save(update_fields=["last_login"])

        response = Response(
            status=status.HTTP_200_OK,
            data={
                "access": user_auth_domain.access,
                "refresh": user_auth_domain.refresh,
            },
        )
        return response


class GeneratePhoneAuthView(PublicAPIView):
    def post(self, request):
        phone_input = request.data["phone"]
        User = get_user_model()
        try:
            phone = slugify_phone_number(phone_input)
        except ValueError:
            raise APIException(message=f"Not a valid phone {phone_input}.")

        try:
            user = User.objects.get(phone=phone)
        except ObjectDoesNotExist:
            raise APIException(message=f"No user found with phone {phone}.")

        auth_service = AuthenticationService.factory()
        challenge = auth_service.create_phone_challenge(phone)
        return Response(
            data={"user_id": user.id, "challenge_id": challenge.id},
            status=status.HTTP_201_CREATED,
        )


@non_atomic_view
class AuthenticateUsingCodeView(PublicAPIView):
    def post(self, request):
        challenge_id = request.data["challenge_id"]
        code = request.data["code"]

        auth_service = AuthenticationService.factory()
        try:
            user_auth_domain = auth_service.auth_user_code_challenge(
                challenge_id=challenge_id, code=code
            )
        except ObjectDoesNotExist:
            raise APIException(message="No active code.")
        except InvalidAuthChallenge:
            raise APIException(message="No active code.")
        except AuthChallengeCodeIncorrect:
            raise APIException(message="Code incorrect please try again")
        except AuthChallengeExpired:
            raise APIException(message="Code expired, new code sent")
        except AuthChallengeTooManyAttempts:
            raise APIException(message="Too many attempts, new code sent")

        response = Response(
            status=status.HTTP_200_OK,
            data={
                "access": user_auth_domain.access,
                "refresh": user_auth_domain.refresh,
            },
        )

        return response
