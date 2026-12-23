from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import jwt
from django.conf import settings
from django.utils import timezone as django_timezone
from rest_framework.exceptions import AuthenticationFailed

from accounts.models import RefreshToken, RefreshTokenFamily, User


def _now() -> datetime:
    return django_timezone.now()


def encode_token(payload: dict) -> str:
    return jwt.encode(payload, settings.JWT_SIGNING_KEY, algorithm="HS256")


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.JWT_SIGNING_KEY, algorithms=["HS256"])
    except jwt.PyJWTError as exc:
        raise AuthenticationFailed("Invalid token.") from exc


def issue_access_token(user: User) -> str:
    now = _now()
    payload = {
        "token_type": "access",
        "sub": str(user.id),
        "role": user.role,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.JWT_ACCESS_TOKEN_LIFETIME_MINUTES)).timestamp()),
        "jti": str(uuid4()),
    }
    return encode_token(payload)


def issue_refresh_token(user: User, family: RefreshTokenFamily) -> tuple[str, RefreshToken]:
    now = _now()
    expires_at = now + timedelta(days=settings.JWT_REFRESH_TOKEN_LIFETIME_DAYS)
    record = RefreshToken.objects.create(
        user=user,
        family=family,
        issued_at=now,
        expires_at=expires_at,
    )
    payload = {
        "token_type": "refresh",
        "sub": str(user.id),
        "jti": str(record.jti),
        "family_id": str(family.id),
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    return encode_token(payload), record


def create_login_family(user: User) -> RefreshTokenFamily:
    return RefreshTokenFamily.objects.create(user=user)


def get_user_from_access_token(token: str) -> User:
    payload = decode_token(token)
    if payload.get("token_type") != "access":
        raise AuthenticationFailed("Invalid token.")
    try:
        user_id = int(payload["sub"])
    except (KeyError, TypeError, ValueError) as exc:
        raise AuthenticationFailed("Invalid token.") from exc
    try:
        user = User.objects.get(pk=user_id)
    except User.DoesNotExist as exc:
        raise AuthenticationFailed("Invalid token.") from exc
    if not user.is_active:
        raise AuthenticationFailed("Invalid token.")
    return user


def parse_refresh_token(token: str) -> tuple[dict, RefreshToken]:
    payload = decode_token(token)
    if payload.get("token_type") != "refresh":
        raise AuthenticationFailed("Invalid token.")
    try:
        jti = UUID(str(payload["jti"]))
        family_id = UUID(str(payload["family_id"]))
        user_id = int(payload["sub"])
    except (KeyError, TypeError, ValueError) as exc:
        raise AuthenticationFailed("Invalid token.") from exc
    try:
        record = RefreshToken.objects.select_related("user", "family").get(jti=jti)
    except RefreshToken.DoesNotExist as exc:
        raise AuthenticationFailed("Invalid token.") from exc
    if record.user_id != user_id or record.family_id != family_id:
        raise AuthenticationFailed("Invalid token.")
    return payload, record


def revoke_family(family: RefreshTokenFamily) -> None:
    now = _now()
    if family.revoked_at is None:
        family.revoked_at = now
        family.save(update_fields=["revoked_at"])
    family.tokens.filter(revoked_at__isnull=True).update(revoked_at=now)
