from __future__ import annotations

import json

import pika
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import transaction
from django.utils import timezone

from services.models import OutboxEvent


def publish_pending_batch(batch_size: int | None = None) -> int:
    size = batch_size or settings.OUTBOX_BATCH_SIZE
    published = 0
    with transaction.atomic():
        records = list(
            OutboxEvent.objects.select_for_update(skip_locked=True)
            .filter(status=OutboxEvent.Status.PENDING)
            .order_by("created_at", "id")[:size]
        )
        if not records:
            return 0
        connection = _connect()
        try:
            channel = connection.channel()
            channel.queue_declare(queue=settings.OUTBOX_QUEUE_NAME, durable=True)
            channel.confirm_delivery()
            for record in records:
                body = json.dumps(
                    {"event_id": str(record.event_id), **record.payload},
                    separators=(",", ":"),
                )
                channel.basic_publish(
                    exchange="",
                    routing_key=settings.OUTBOX_QUEUE_NAME,
                    body=body.encode("utf-8"),
                    properties=pika.BasicProperties(
                        content_type="application/json",
                        delivery_mode=pika.DeliveryMode.Persistent,
                        message_id=str(record.event_id),
                    ),
                    mandatory=True,
                )
                record.status = OutboxEvent.Status.PUBLISHED
                record.published_at = timezone.now()
                record.save(update_fields=["status", "published_at"])
                published += 1
        finally:
            connection.close()
    return published


def _connect() -> pika.BlockingConnection:
    if not settings.RABBITMQ_URL:
        raise ImproperlyConfigured("RABBITMQ_URL must be set to publish Outbox events.")
    parameters = pika.URLParameters(settings.RABBITMQ_URL)
    return pika.BlockingConnection(parameters)
