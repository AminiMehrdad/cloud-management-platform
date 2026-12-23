from django.middleware.csrf import CsrfViewMiddleware

from common.exceptions import CsrfFailed


def enforce_csrf(request) -> None:
    django_request = getattr(request, "_request", request)

    def dummy_get_response(inner_request):
        return None

    middleware = CsrfViewMiddleware(dummy_get_response)
    middleware.process_request(django_request)
    reason = middleware.process_view(django_request, dummy_get_response, (), {})
    if reason is not None:
        raise CsrfFailed()
