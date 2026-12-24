from django.conf import settings
from django.contrib.auth import authenticate
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed, ValidationError
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.authentication import BearerChallengeAuthentication
from accounts.cookies import (
    REFRESH_COOKIE_NAME,
    clear_refresh_cookie,
    ensure_csrf_cookie,
    set_refresh_cookie,
)
from accounts.delivery import require_token_delivery
from accounts.jwt import (
    create_login_family,
    issue_access_token,
    issue_refresh_token,
    parse_refresh_token,
    revoke_family,
)
from accounts.models import RefreshToken, RefreshTokenFamily
from accounts.serializers import (
    LoginResponseSerializer,
    LoginSerializer,
    RefreshResponseSerializer,
    RefreshSerializer,
    UserSerializer,
)
from common.csrf import enforce_csrf
from common.permissions import IsPanelUser
from common.schema import ErrorResponseSerializer

TOKEN_DELIVERY_HEADER = OpenApiParameter(
    name="X-Token-Delivery",
    location=OpenApiParameter.HEADER,
    required=True,
    type=str,
    enum=["cookie", "body"],
)


def _auth_error() -> None:
    raise AuthenticationFailed("Authentication credentials were not provided or are invalid.")


def _access_expires_in() -> int:
    return settings.JWT_ACCESS_TOKEN_LIFETIME_MINUTES * 60


class LoginView(APIView):
    authentication_classes = [BearerChallengeAuthentication]
    permission_classes = [AllowAny]

    @extend_schema(
        auth=[],
        parameters=[TOKEN_DELIVERY_HEADER],
        request=LoginSerializer,
        responses={200: LoginResponseSerializer, 400: ErrorResponseSerializer, 401: ErrorResponseSerializer},
    )
    def post(self, request):
        mode = require_token_delivery(request)
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(
            request,
            username=serializer.validated_data["username"],
            password=serializer.validated_data["password"],
        )
        if user is None or not user.is_active:
            _auth_error()

        family = create_login_family(user)
        access_token = issue_access_token(user)
        refresh_token, _record = issue_refresh_token(user, family)
        payload = {
            "access_token": access_token,
            "token_type": "Bearer",
            "expires_in": _access_expires_in(),
            "user": UserSerializer(user).data,
        }
        if mode == "body":
            payload["refresh_token"] = refresh_token
        response = Response(payload, status=status.HTTP_200_OK)
        if mode == "cookie":
            set_refresh_cookie(response, refresh_token)
            ensure_csrf_cookie(request)
        return response


class RefreshView(APIView):
    authentication_classes = [BearerChallengeAuthentication]
    permission_classes = [AllowAny]

    @extend_schema(
        auth=[],
        parameters=[TOKEN_DELIVERY_HEADER],
        request=RefreshSerializer,
        responses={200: RefreshResponseSerializer, 400: ErrorResponseSerializer, 401: ErrorResponseSerializer},
    )
    def post(self, request):
        mode = require_token_delivery(request)
        raw_token = _read_refresh_token(request, mode)
        if mode == "cookie":
            enforce_csrf(request)

        reuse_detected = False
        with transaction.atomic():
            _payload, record = parse_refresh_token(raw_token)
            family = RefreshTokenFamily.objects.select_for_update().get(pk=record.family_id)
            record = RefreshToken.objects.select_for_update().select_related("user").get(pk=record.jti)
            now = timezone.now()
            if (
                family.is_revoked
                or record.expires_at <= now
                or not record.user.is_active
            ):
                _auth_error()
            if record.is_revoked:
                revoke_family(family)
                reuse_detected = True
            else:
                access_token = issue_access_token(record.user)
                new_refresh, new_record = issue_refresh_token(record.user, family)
                record.revoked_at = now
                record.replaced_by = new_record
                record.save(update_fields=["revoked_at", "replaced_by"])

        if reuse_detected:
            _auth_error()

        payload = {
            "access_token": access_token,
            "token_type": "Bearer",
            "expires_in": _access_expires_in(),
        }
        if mode == "body":
            payload["refresh_token"] = new_refresh
        response = Response(payload, status=status.HTTP_200_OK)
        if mode == "cookie":
            set_refresh_cookie(response, new_refresh)
        return response


class LogoutView(APIView):
    permission_classes = [IsPanelUser]

    @extend_schema(
        parameters=[TOKEN_DELIVERY_HEADER],
        request=RefreshSerializer,
        responses={204: None, 400: ErrorResponseSerializer, 401: ErrorResponseSerializer},
    )
    def post(self, request):
        mode = require_token_delivery(request)
        raw_token = _read_refresh_token(request, mode)
        if mode == "cookie":
            enforce_csrf(request)

        with transaction.atomic():
            try:
                _payload, record = parse_refresh_token(raw_token)
            except AuthenticationFailed:
                _auth_error()
            family = RefreshTokenFamily.objects.select_for_update().get(pk=record.family_id)
            record = RefreshToken.objects.select_for_update().get(pk=record.jti)
            if record.user_id != request.user.id:
                _auth_error()
            revoke_family(family)

        response = Response(status=status.HTTP_204_NO_CONTENT)
        if mode == "cookie":
            clear_refresh_cookie(response)
        return response


class MeView(APIView):
    permission_classes = [IsPanelUser]

    @extend_schema(responses={200: UserSerializer, 401: ErrorResponseSerializer})
    def get(self, request):
        return Response(UserSerializer(request.user).data)


def _read_refresh_token(request, mode: str) -> str:
    if mode == "cookie":
        token = request.COOKIES.get(REFRESH_COOKIE_NAME)
        if not token:
            _auth_error()
        return token
    serializer = RefreshSerializer(data=request.data)
    if not serializer.is_valid() or not serializer.validated_data.get("refresh_token"):
        raise ValidationError({"refresh_token": ["This field is required."]})
    return serializer.validated_data["refresh_token"]
