from rest_framework.exceptions import ValidationError


def require_token_delivery(request) -> str:
    mode = request.headers.get("X-Token-Delivery")
    if mode not in {"cookie", "body"}:
        raise ValidationError(
            {"X-Token-Delivery": ["This header is required and must be cookie or body."]}
        )
    return mode
