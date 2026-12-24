from pathlib import Path

from django.conf import settings
from django.http import Http404, HttpResponse
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

SCHEMA_FILES = {
    "php": (
        Path("/app/openapi/php.yaml"),
        Path(settings.BASE_DIR) / "openapi" / "php.yaml",
        Path(settings.BASE_DIR).parent / "services" / "php-service" / "openapi.yaml",
    ),
    "go": (
        Path("/app/openapi/go.yaml"),
        Path(settings.BASE_DIR) / "openapi" / "go.yaml",
        Path(settings.BASE_DIR).parent / "services" / "go-service" / "openapi.yaml",
    ),
}


def resolve_schema_path(service: str) -> Path:
    for candidate in SCHEMA_FILES[service]:
        if candidate.is_file():
            return candidate
    raise Http404("OpenAPI schema is not available.")


@extend_schema(exclude=True)
class OpenApiYamlView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]
    service = ""

    def get(self, request):
        schema_path = resolve_schema_path(self.service)
        return HttpResponse(
            schema_path.read_text(encoding="utf-8"),
            content_type="application/yaml; charset=utf-8",
        )


class PhpOpenApiView(OpenApiYamlView):
    service = "php"


class GoOpenApiView(OpenApiYamlView):
    service = "go"
