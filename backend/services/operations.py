from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError

from common.cache import invalidate_service_cache
from customers.models import Customer
from services.models import OutboxEvent, Service, ServiceStatusHistory, ServiceType


def create_service(*, user, data: dict) -> Service:
    try:
        service_type = ServiceType.objects.get(pk=data["service_type_id"])
    except ServiceType.DoesNotExist as exc:
        raise NotFound() from exc
    if not service_type.is_active:
        raise ValidationError({"service_type_id": ["This service type is inactive."]})

    with transaction.atomic():
        try:
            customer = Customer.objects.select_for_update().get(pk=data["customer_id"])
        except Customer.DoesNotExist as exc:
            raise NotFound() from exc
        service = Service.objects.create(
            name=data["name"],
            customer=customer,
            service_type=service_type,
            status=data["status"],
            creation_date=data["creation_date"],
        )
        ServiceStatusHistory.objects.create(
            service=service,
            old_status=None,
            new_status=service.status,
            changed_by=user,
            changed_at=timezone.now(),
            reason=None,
        )
    return service


def change_service_status(*, user, service_id: int, new_status: str, reason: str | None) -> Service:
    with transaction.atomic():
        try:
            service = Service.objects.select_for_update().get(pk=service_id)
        except Service.DoesNotExist as exc:
            raise NotFound() from exc

        old_status = service.status
        if old_status == new_status:
            return service

        service.status = new_status
        service.event_version += 1
        service.save(update_fields=["status", "event_version", "updated_at"])
        history = ServiceStatusHistory.objects.create(
            service=service,
            old_status=old_status,
            new_status=new_status,
            changed_by=user,
            changed_at=timezone.now(),
            reason=reason or None,
        )
        event = OutboxEvent.objects.create(
            event_type="service.status_changed",
            payload={},
        )
        event.payload = {
            "event_id": str(event.event_id),
            "event_type": "service.status_changed",
            "version": service.event_version,
            "occurred_at": history.changed_at.isoformat().replace("+00:00", "Z"),
            "service_id": service.id,
            "customer_id": service.customer_id,
            "old_status": old_status,
            "new_status": new_status,
            "changed_by_id": user.id,
            "reason": history.reason,
        }
        event.save(update_fields=["payload"])
        transaction.on_commit(lambda: invalidate_service_cache(service.id))
    return service
