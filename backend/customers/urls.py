from django.urls import path

from customers.views import CustomerDetailView, CustomerListCreateView, CustomerServiceListView

urlpatterns = [
    path("", CustomerListCreateView.as_view(), name="customer-list"),
    path("<int:customer_id>/", CustomerDetailView.as_view(), name="customer-detail"),
    path(
        "<int:customer_id>/services/",
        CustomerServiceListView.as_view(),
        name="customer-service-list",
    ),
]
