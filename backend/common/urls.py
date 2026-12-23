from django.urls import path

from common.views import LiveHealthView

urlpatterns = [
    path("live/", LiveHealthView.as_view(), name="health-live"),
]
