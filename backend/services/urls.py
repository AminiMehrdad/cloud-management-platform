from django.urls import path

from services.views import (
    ServiceDetailView,
    ServiceListCreateView,
    ServiceStatusHistoryView,
    ServiceStatusView,
)

urlpatterns = [
    path("", ServiceListCreateView.as_view(), name="service-list"),
    path("<int:service_id>/", ServiceDetailView.as_view(), name="service-detail"),
    path("<int:service_id>/status/", ServiceStatusView.as_view(), name="service-status"),
    path(
        "<int:service_id>/status-history/",
        ServiceStatusHistoryView.as_view(),
        name="service-status-history",
    ),
]
