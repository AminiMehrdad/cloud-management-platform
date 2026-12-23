from django.conf import settings
from django.core.cache import cache


def customer_detail_key(customer_id: int) -> str:
    return f"customer:detail:{customer_id}"


def service_detail_key(service_id: int) -> str:
    return f"service:detail:{service_id}"


def service_types_key(is_active: bool) -> str:
    return f"service_types:catalog:{int(is_active)}"


def cache_get(key: str):
    try:
        return cache.get(key)
    except Exception:
        return None


def cache_set(key: str, value) -> None:
    try:
        cache.set(key, value, timeout=settings.CACHE_TTL_SECONDS)
    except Exception:
        return


def cache_delete(*keys: str) -> None:
    if not keys:
        return
    try:
        cache.delete_many(list(keys))
    except Exception:
        return


def invalidate_customer_cache(customer_id: int, service_ids: list[int] | None = None) -> None:
    keys = [customer_detail_key(customer_id)]
    if service_ids:
        keys.extend(service_detail_key(service_id) for service_id in service_ids)
    cache_delete(*keys)


def invalidate_service_cache(service_id: int) -> None:
    cache_delete(service_detail_key(service_id))
