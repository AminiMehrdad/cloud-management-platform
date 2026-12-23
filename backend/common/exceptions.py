from rest_framework import status
from rest_framework.exceptions import (
    APIException,
    AuthenticationFailed,
    NotAuthenticated,
    NotFound,
    PermissionDenied,
    ValidationError,
)
from rest_framework.response import Response
from rest_framework.views import exception_handler


class ConflictError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_code = "conflict"
    default_detail = "Conflict."

    def __init__(self, message: str, details: dict | None = None, code: str = "conflict"):
        super().__init__(detail=message)
        self.api_code = code
        self.api_details = details or {}


class CsrfFailed(APIException):
    status_code = status.HTTP_403_FORBIDDEN
    default_code = "csrf_failed"
    default_detail = "CSRF verification failed."


def error_payload(code: str, message: str, details: dict | None = None) -> dict:
    return {"error": {"code": code, "message": message, "details": details or {}}}


def _normalize_details(data) -> dict:
    if isinstance(data, dict):
        normalized = {}
        for key, value in data.items():
            if isinstance(value, list):
                normalized[key] = [str(item) for item in value]
            else:
                normalized[key] = [str(value)]
        return normalized
    if isinstance(data, list):
        return {"non_field_errors": [str(item) for item in data]}
    return {"non_field_errors": [str(data)]}


def api_exception_handler(exc, context):
    if isinstance(exc, ConflictError):
        return Response(
            error_payload(exc.api_code, str(exc.detail), exc.api_details),
            status=exc.status_code,
        )
    if isinstance(exc, CsrfFailed):
        return Response(
            error_payload("csrf_failed", "CSRF verification failed."),
            status=status.HTTP_403_FORBIDDEN,
        )

    response = exception_handler(exc, context)
    if response is None:
        return Response(
            error_payload("server_error", "An unexpected error occurred."),
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    if isinstance(exc, (NotAuthenticated, AuthenticationFailed)):
        response.data = error_payload(
            "authentication_failed",
            "Authentication credentials were not provided or are invalid.",
        )
        response["WWW-Authenticate"] = "Bearer"
        return response
    if isinstance(exc, PermissionDenied):
        response.data = error_payload(
            "permission_denied",
            "You do not have permission to perform this action.",
        )
        return response
    if isinstance(exc, NotFound):
        response.data = error_payload("not_found", "The requested resource was not found.")
        return response
    if isinstance(exc, ValidationError):
        response.data = error_payload(
            "validation_error",
            "Request validation failed.",
            _normalize_details(response.data),
        )
        return response

    response.data = error_payload("server_error", "An unexpected error occurred.")
    return response
