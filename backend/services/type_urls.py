from django.urls import path

from services.views import ServiceTypeListView

urlpatterns = [
    path("", ServiceTypeListView.as_view(), name="service-type-list"),
]
