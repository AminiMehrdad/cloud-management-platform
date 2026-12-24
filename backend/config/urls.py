from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from common.openapi_docs import GoOpenApiView, PhpOpenApiView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", include("common.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/php.yaml", PhpOpenApiView.as_view(), name="php-openapi"),
    path("api/docs/go.yaml", GoOpenApiView.as_view(), name="go-openapi"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path("api/v1/auth/", include("accounts.urls")),
    path("api/v1/customers/", include("customers.urls")),
    path("api/v1/service-types/", include("services.type_urls")),
    path("api/v1/services/", include("services.urls")),
]
