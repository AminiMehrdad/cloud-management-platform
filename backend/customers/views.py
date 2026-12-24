from django.db import IntegrityError, transaction
from django.db.models import Q
from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.views import APIView

from common.cache import (
    cache_get,
    cache_set,
    customer_detail_key,
    invalidate_customer_cache,
)
from common.exceptions import ConflictError
from common.pagination import StandardPagination
from common.permissions import ReadOnlyOrAdminManager
from common.query import parse_ordering
from common.schema import PAGE_PARAMETERS, ErrorResponseSerializer, paginated_response
from customers.models import Customer
from customers.serializers import CustomerSerializer
from services.models import Service
from services.serializers import ServiceSerializer
from services.views import filter_services

CUSTOMER_ORDERING = {
    "last_name",
    "-last_name",
    "registration_date",
    "-registration_date",
    "id",
    "-id",
}
CUSTOMER_FIELDS = {
    "first_name",
    "last_name",
    "email",
    "phone_number",
    "registration_date",
}


def _duplicate_email_error() -> ConflictError:
    return ConflictError(
        "A customer with this email already exists.",
        details={"email": ["A customer with this email already exists."]},
    )


class CustomerListCreateView(APIView):
    permission_classes = [ReadOnlyOrAdminManager]

    @extend_schema(
        operation_id="customer_list",
        parameters=[
            *PAGE_PARAMETERS,
            OpenApiParameter("search", str, OpenApiParameter.QUERY, required=False),
            OpenApiParameter("email", str, OpenApiParameter.QUERY, required=False),
            OpenApiParameter("ordering", str, OpenApiParameter.QUERY, required=False),
        ],
        responses={200: paginated_response("PaginatedCustomerList", CustomerSerializer)},
    )
    def get(self, request):
        queryset = Customer.objects.all()
        search = request.query_params.get("search")
        email = request.query_params.get("email")
        if search:
            queryset = queryset.filter(
                Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(email__icontains=search)
            )
        if email:
            queryset = queryset.filter(email__iexact=email.strip())
        ordering = parse_ordering(
            request.query_params.get("ordering"),
            CUSTOMER_ORDERING,
            "last_name",
        )
        if ordering in {"last_name", "-last_name"}:
            prefix = "-" if ordering.startswith("-") else ""
            queryset = queryset.order_by(f"{prefix}last_name", f"{prefix}first_name", f"{prefix}id")
        else:
            queryset = queryset.order_by(ordering, "id")
        paginator = StandardPagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        return paginator.get_paginated_response(CustomerSerializer(page, many=True).data)

    @extend_schema(
        request=CustomerSerializer,
        responses={
            201: CustomerSerializer,
            400: ErrorResponseSerializer,
            409: ErrorResponseSerializer,
        },
    )
    def post(self, request):
        serializer = CustomerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        if Customer.objects.filter(email__iexact=email).exists():
            raise _duplicate_email_error()
        try:
            customer = serializer.save()
        except IntegrityError as exc:
            raise _duplicate_email_error() from exc
        return Response(CustomerSerializer(customer).data, status=status.HTTP_201_CREATED)


class CustomerDetailView(APIView):
    permission_classes = [ReadOnlyOrAdminManager]

    def get_object(self, customer_id: int) -> Customer:
        try:
            return Customer.objects.get(pk=customer_id)
        except Customer.DoesNotExist as exc:
            raise NotFound() from exc

    @extend_schema(
        operation_id="customer_retrieve",
        responses={200: CustomerSerializer, 404: ErrorResponseSerializer},
    )
    def get(self, request, customer_id: int):
        cached = cache_get(customer_detail_key(customer_id))
        if cached is not None:
            return Response(cached)
        payload = CustomerSerializer(self.get_object(customer_id)).data
        cache_set(customer_detail_key(customer_id), payload)
        return Response(payload)

    @extend_schema(
        request=CustomerSerializer,
        responses={
            200: CustomerSerializer,
            400: ErrorResponseSerializer,
            404: ErrorResponseSerializer,
            409: ErrorResponseSerializer,
        },
    )
    def patch(self, request, customer_id: int):
        customer = self.get_object(customer_id)
        if not any(field in request.data for field in CUSTOMER_FIELDS):
            raise ValidationError({"non_field_errors": ["At least one field is required."]})
        serializer = CustomerSerializer(customer, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data.get("email")
        if email and Customer.objects.filter(email__iexact=email).exclude(pk=customer.pk).exists():
            raise _duplicate_email_error()
        try:
            with transaction.atomic():
                customer = serializer.save()
                service_ids = list(
                    Service.objects.filter(customer=customer).values_list("id", flat=True)
                )
                transaction.on_commit(
                    lambda: invalidate_customer_cache(customer.id, service_ids)
                )
        except IntegrityError as exc:
            raise _duplicate_email_error() from exc
        return Response(CustomerSerializer(customer).data)

    @extend_schema(
        responses={
            204: None,
            404: ErrorResponseSerializer,
            409: ErrorResponseSerializer,
        }
    )
    def delete(self, request, customer_id: int):
        with transaction.atomic():
            try:
                customer = Customer.objects.select_for_update().get(pk=customer_id)
            except Customer.DoesNotExist as exc:
                raise NotFound() from exc
            if Service.objects.filter(customer=customer).exists():
                raise ConflictError(
                    "Customer cannot be deleted while services still exist.",
                    details={"customer_id": customer.id},
                    code="customer_has_services",
                )
            customer.delete()
            transaction.on_commit(lambda: invalidate_customer_cache(customer_id))
        return Response(status=status.HTTP_204_NO_CONTENT)


class CustomerServiceListView(APIView):
    permission_classes = [ReadOnlyOrAdminManager]

    @extend_schema(
        parameters=[
            *PAGE_PARAMETERS,
            OpenApiParameter("status", str, OpenApiParameter.QUERY, required=False),
            OpenApiParameter("service_type_id", int, OpenApiParameter.QUERY, required=False),
            OpenApiParameter("search", str, OpenApiParameter.QUERY, required=False),
            OpenApiParameter("ordering", str, OpenApiParameter.QUERY, required=False),
        ],
        responses={
            200: paginated_response("PaginatedCustomerServiceList", ServiceSerializer),
            404: ErrorResponseSerializer,
        },
    )
    def get(self, request, customer_id: int):
        if not Customer.objects.filter(pk=customer_id).exists():
            raise NotFound()
        queryset = Service.objects.select_related("customer", "service_type").filter(
            customer_id=customer_id
        )
        queryset = filter_services(queryset, request, allow_customer_filter=False)
        paginator = StandardPagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        return paginator.get_paginated_response(ServiceSerializer(page, many=True).data)
