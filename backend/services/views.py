from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.views import APIView

from common.cache import cache_get, cache_set, service_detail_key, service_types_key
from common.pagination import StandardPagination
from common.permissions import ReadOnlyOrAdminManager
from common.query import parse_bool, parse_ordering
from common.schema import PAGE_PARAMETERS, ErrorResponseSerializer, paginated_response
from services.models import Service, ServiceStatus, ServiceStatusHistory, ServiceType
from services.operations import change_service_status, create_service
from services.serializers import (
    ServiceCreateSerializer,
    ServiceSerializer,
    ServiceStatusChangeSerializer,
    ServiceStatusHistorySerializer,
    ServiceTypeSerializer,
)

SERVICE_ORDERING = {"id", "-id", "name", "-name"}


def filter_services(queryset, request, allow_customer_filter: bool = True):
    status_value = request.query_params.get("status")
    if status_value:
        if status_value not in ServiceStatus.values:
            raise ValidationError({"status": ["Enter a valid status."]})
        queryset = queryset.filter(status=status_value)
    service_type_id = request.query_params.get("service_type_id")
    if service_type_id:
        try:
            queryset = queryset.filter(service_type_id=int(service_type_id))
        except ValueError as exc:
            raise ValidationError({"service_type_id": ["Enter a valid integer."]}) from exc
    if allow_customer_filter:
        customer_id = request.query_params.get("customer_id")
        if customer_id:
            try:
                queryset = queryset.filter(customer_id=int(customer_id))
            except ValueError as exc:
                raise ValidationError({"customer_id": ["Enter a valid integer."]}) from exc
    search = request.query_params.get("search")
    if search:
        queryset = queryset.filter(name__icontains=search)
    ordering = parse_ordering(request.query_params.get("ordering"), SERVICE_ORDERING, "-id")
    return queryset.order_by(ordering)


class ServiceTypeListView(APIView):
    permission_classes = [ReadOnlyOrAdminManager]

    @extend_schema(
        parameters=[
            *PAGE_PARAMETERS,
            OpenApiParameter("is_active", bool, OpenApiParameter.QUERY, required=False),
        ],
        responses={200: paginated_response("PaginatedServiceTypeList", ServiceTypeSerializer)},
    )
    def get(self, request):
        is_active = parse_bool(request.query_params.get("is_active"), True)
        cached = cache_get(service_types_key(is_active))
        if cached is None:
            queryset = ServiceType.objects.filter(is_active=is_active).order_by("id")
            cached = ServiceTypeSerializer(queryset, many=True).data
            cache_set(service_types_key(is_active), cached)
        paginator = StandardPagination()
        paginator.get_page_size(request)
        return paginator.paginate_list(cached, request)


class ServiceListCreateView(APIView):
    permission_classes = [ReadOnlyOrAdminManager]

    @extend_schema(
        operation_id="service_list",
        parameters=[
            *PAGE_PARAMETERS,
            OpenApiParameter("status", str, OpenApiParameter.QUERY, required=False),
            OpenApiParameter("service_type_id", int, OpenApiParameter.QUERY, required=False),
            OpenApiParameter("customer_id", int, OpenApiParameter.QUERY, required=False),
            OpenApiParameter("search", str, OpenApiParameter.QUERY, required=False),
            OpenApiParameter("ordering", str, OpenApiParameter.QUERY, required=False),
        ],
        responses={200: paginated_response("PaginatedServiceList", ServiceSerializer)},
    )
    def get(self, request):
        queryset = Service.objects.select_related("customer", "service_type")
        queryset = filter_services(queryset, request)
        paginator = StandardPagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        return paginator.get_paginated_response(ServiceSerializer(page, many=True).data)

    @extend_schema(
        request=ServiceCreateSerializer,
        responses={
            201: ServiceSerializer,
            400: ErrorResponseSerializer,
            404: ErrorResponseSerializer,
        },
    )
    def post(self, request):
        serializer = ServiceCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        service = create_service(user=request.user, data=serializer.validated_data)
        service = Service.objects.select_related("customer", "service_type").get(pk=service.pk)
        return Response(ServiceSerializer(service).data, status=status.HTTP_201_CREATED)


class ServiceDetailView(APIView):
    permission_classes = [ReadOnlyOrAdminManager]

    @extend_schema(
        operation_id="service_retrieve",
        responses={200: ServiceSerializer, 404: ErrorResponseSerializer},
    )
    def get(self, request, service_id: int):
        cached = cache_get(service_detail_key(service_id))
        if cached is not None:
            return Response(cached)
        try:
            service = Service.objects.select_related("customer", "service_type").get(pk=service_id)
        except Service.DoesNotExist as exc:
            raise NotFound() from exc
        payload = ServiceSerializer(service).data
        cache_set(service_detail_key(service_id), payload)
        return Response(payload)


class ServiceStatusView(APIView):
    permission_classes = [ReadOnlyOrAdminManager]

    @extend_schema(
        request=ServiceStatusChangeSerializer,
        responses={
            200: ServiceSerializer,
            400: ErrorResponseSerializer,
            404: ErrorResponseSerializer,
        },
    )
    def post(self, request, service_id: int):
        serializer = ServiceStatusChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        service = change_service_status(
            user=request.user,
            service_id=service_id,
            new_status=serializer.validated_data["status"],
            reason=serializer.validated_data.get("reason"),
        )
        service = Service.objects.select_related("customer", "service_type").get(pk=service.pk)
        return Response(ServiceSerializer(service).data)


class ServiceStatusHistoryView(APIView):
    permission_classes = [ReadOnlyOrAdminManager]

    @extend_schema(
        parameters=PAGE_PARAMETERS,
        responses={
            200: paginated_response(
                "PaginatedServiceStatusHistory",
                ServiceStatusHistorySerializer,
            ),
            404: ErrorResponseSerializer,
        },
    )
    def get(self, request, service_id: int):
        if not Service.objects.filter(pk=service_id).exists():
            raise NotFound()
        queryset = (
            ServiceStatusHistory.objects.select_related("changed_by")
            .filter(service_id=service_id)
            .order_by("-changed_at", "-id")
        )
        paginator = StandardPagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        return paginator.get_paginated_response(
            ServiceStatusHistorySerializer(page, many=True).data
        )
