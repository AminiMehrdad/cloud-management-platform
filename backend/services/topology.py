from django.conf import settings


def declare_status_topology(channel) -> None:
    exchange = settings.OUTBOX_EXCHANGE_NAME
    queue = settings.OUTBOX_QUEUE_NAME
    routing_key = settings.OUTBOX_ROUTING_KEY
    dlx = settings.OUTBOX_DLX_NAME
    dlq = settings.OUTBOX_DLQ_NAME

    channel.exchange_declare(exchange=exchange, exchange_type="direct", durable=True)
    channel.exchange_declare(exchange=dlx, exchange_type="direct", durable=True)
    channel.queue_declare(queue=dlq, durable=True)
    channel.queue_bind(queue=dlq, exchange=dlx, routing_key=routing_key)
    channel.queue_declare(
        queue=queue,
        durable=True,
        arguments={
            "x-dead-letter-exchange": dlx,
            "x-dead-letter-routing-key": routing_key,
        },
    )
    channel.queue_bind(queue=queue, exchange=exchange, routing_key=routing_key)
