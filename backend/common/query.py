from rest_framework.exceptions import ValidationError


def parse_ordering(raw: str | None, allowed: set[str], default: str) -> str:
    if raw is None or raw == "":
        return default
    if raw not in allowed:
        raise ValidationError({"ordering": ["Unknown ordering field."]})
    return raw


def parse_bool(raw: str | None, default: bool) -> bool:
    if raw is None or raw == "":
        return default
    value = raw.strip().lower()
    if value in {"1", "true", "yes"}:
        return True
    if value in {"0", "false", "no"}:
        return False
    raise ValidationError({"is_active": ["Enter a valid boolean."]})
