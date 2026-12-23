import uuid

from django.conf import settings
from django.db import models


class ServiceStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    SUSPENDED = "suspended", "Suspended"


class ServiceType(models.Model):
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=100, unique=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "service_types"

    def __str__(self) -> str:
        return self.name


class Service(models.Model):
    name = models.CharField(max_length=150)
    service_type = models.ForeignKey(
        ServiceType,
        on_delete=models.PROTECT,
        related_name="services",
    )
    status = models.CharField(max_length=20, choices=ServiceStatus.choices)
    event_version = models.PositiveIntegerField(default=0)
    customer = models.ForeignKey(
        "customers.Customer",
        on_delete=models.PROTECT,
        related_name="services",
    )
    creation_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "services"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=ServiceStatus.values),
                name="services_status_valid",
            )
        ]
        indexes = [
            models.Index(fields=["customer"], name="services_customer_idx"),
            models.Index(fields=["status"], name="services_status_idx"),
            models.Index(fields=["customer", "status"], name="services_cust_status_idx"),
            models.Index(fields=["service_type", "status"], name="services_type_status_idx"),
            models.Index(fields=["creation_date"], name="services_created_date_idx"),
        ]

    def __str__(self) -> str:
        return self.name


class ServiceStatusHistory(models.Model):
    service = models.ForeignKey(
        Service,
        on_delete=models.PROTECT,
        related_name="status_history",
    )
    old_status = models.CharField(
        max_length=20,
        choices=ServiceStatus.choices,
        null=True,
        blank=True,
    )
    new_status = models.CharField(max_length=20, choices=ServiceStatus.choices)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="service_status_changes",
    )
    changed_at = models.DateTimeField()
    reason = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "service_status_history"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(old_status__isnull=True)
                | models.Q(old_status__in=ServiceStatus.values),
                name="history_old_status_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(new_status__in=ServiceStatus.values),
                name="history_new_status_valid",
            ),
        ]
        indexes = [
            models.Index(fields=["service", "-changed_at"], name="history_service_changed_idx"),
        ]


class OutboxEvent(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PUBLISHED = "published", "Published"

    event_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    event_type = models.CharField(max_length=100)
    payload = models.JSONField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "outbox_events"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(event_type="service.status_changed"),
                name="outbox_event_type_valid",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["pending", "published"]),
                name="outbox_status_valid",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(status="pending", published_at__isnull=True)
                    | models.Q(status="published", published_at__isnull=False)
                ),
                name="outbox_published_at_matches_status",
            ),
        ]
        indexes = [
            models.Index(
                fields=["created_at", "id"],
                name="outbox_pending_idx",
                condition=models.Q(status="pending"),
            )
        ]
