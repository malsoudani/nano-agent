from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from backend.settings import APP_DOMAIN_NAME


def generate_auth_challenge_url(user, redirect_on_login: str | None = None):
    additional_query_string = (
        f"redirect={redirect_on_login}" if redirect_on_login is not None else ""
    )
    token = default_token_generator.make_token(user)
    uidb64 = urlsafe_base64_encode(force_bytes(user.pk))

    # if/when APP_DOMAIN_NAME includes the string "localhost", we need to change this to http
    base_url = (
        f"https://{APP_DOMAIN_NAME}"
        if "localhost" not in APP_DOMAIN_NAME
        else f"http://{APP_DOMAIN_NAME}"
    )

    return f"{base_url}/auth/session/claim/{uidb64}/{token}?{additional_query_string}"


def generate_auth_code_challenge_url(auth_pc, redirect_on_login: str | None = None):
    additional_query_string = (
        f"redirect={redirect_on_login}" if redirect_on_login is not None else ""
    )
    # if/when APP_DOMAIN_NAME includes the string "localhost", we need to change this to http
    base_url = (
        f"https://{APP_DOMAIN_NAME}"
        if "localhost" not in APP_DOMAIN_NAME
        else f"http://{APP_DOMAIN_NAME}"
    )

    return f"{base_url}/auth/otp/{auth_pc.id}?{additional_query_string}"
