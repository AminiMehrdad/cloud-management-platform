from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", include("common.urls")),
    path("api/v1/auth/", include("accounts.urls")),
    path("api/v1/customers/", include("customers.urls")),
    path("api/v1/service-types/", include("services.type_urls")),
    path("api/v1/services/", include("services.urls")),
]
