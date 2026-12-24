from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from customers.models import Customer
from services.models import Service, ServiceStatus, ServiceStatusHistory, ServiceType


class NestedCustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ("id", "first_name", "last_name")


class NestedServiceTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceType
        fields = ("id", "code", "name")


class ServiceTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceType
        fields = ("id", "code", "name", "is_active")


class ServiceSerializer(serializers.ModelSerializer):
    customer = NestedCustomerSerializer(read_only=True)
    service_type = NestedServiceTypeSerializer(read_only=True)

    class Meta:
        model = Service
        fields = ("id", "name", "status", "creation_date", "customer", "service_type")


class ServiceCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)
    customer_id = serializers.IntegerField()
    service_type_id = serializers.IntegerField()
    status = serializers.ChoiceField(choices=ServiceStatus.choices, default=ServiceStatus.ACTIVE)
    creation_date = serializers.DateField()

    def validate_name(self, value: str) -> str:
        value = value.strip()
        if not value:
            raise serializers.ValidationError("This field may not be blank.")
        return value


class ServiceStatusChangeSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=ServiceStatus.choices)
    reason = serializers.CharField(required=False, allow_blank=True, max_length=500)


class HistoryActorSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    username = serializers.CharField()
    role = serializers.CharField()


class ServiceStatusHistorySerializer(serializers.ModelSerializer):
    changed_by = serializers.SerializerMethodField()

    class Meta:
        model = ServiceStatusHistory
        fields = ("id", "old_status", "new_status", "changed_at", "reason", "changed_by")

    @extend_schema_field(HistoryActorSerializer(allow_null=True))
    def get_changed_by(self, obj: ServiceStatusHistory):
        if obj.changed_by is None:
            return None
        return {
            "id": obj.changed_by.id,
            "username": obj.changed_by.username,
            "role": obj.changed_by.role,
        }
