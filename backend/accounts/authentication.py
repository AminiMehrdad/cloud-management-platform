from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed

from accounts.jwt import get_user_from_access_token


class JWTAuthentication(BaseAuthentication):
    def authenticate(self, request):
        header = get_authorization_header(request).decode("utf-8")
        if not header:
            return None
        parts = header.split()
        if len(parts) != 2 or parts[0] != "Bearer":
            raise AuthenticationFailed("Invalid token.")
        user = get_user_from_access_token(parts[1])
        return (user, parts[1])

    def authenticate_header(self, request) -> str:
        return "Bearer"


class BearerChallengeAuthentication(BaseAuthentication):
    """Ignore credentials, but keep DRF 401 responses with WWW-Authenticate."""

    def authenticate(self, request):
        return None

    def authenticate_header(self, request) -> str:
        return "Bearer"
