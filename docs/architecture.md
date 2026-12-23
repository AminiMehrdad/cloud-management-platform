# Architecture

This project is a customer and cloud-service management panel.

## Components

| Component | Role |
|---|---|
| React frontend | User interface for customers and services |
| Django REST API | Business logic, authentication, validation, and PostgreSQL access |
| PostgreSQL | Source of truth for customers and services |
| Redis | Short-lived cache for customer details, service details, and the service-type catalog |
| RabbitMQ | Durable broker for `service.status_changed` events |
| Outbox publisher | Publishes pending Outbox records after Django commits a status change |
| Go service | Health API and RabbitMQ consumer for service status |
| PHP service | Simple API that reads customers and changes service status through Django |
| Docker Compose | Local run of the full stack |

React, PHP, and Go do not write Django-owned tables. PHP calls Django HTTP APIs.

## Data flow

1. A panel user signs in through Django.
2. React calls Django REST APIs with the access token.
3. Django validates input and reads or writes PostgreSQL. Cache entries are cleared with `transaction.on_commit`.
4. A real status change writes an Outbox record in the same transaction. The API response does not wait for RabbitMQ.
5. The publisher declares the durable exchange, queue, and dead-letter queue, then publishes a persistent message with confirms and `mandatory`.
6. Go consumes the event, ignores duplicate or older versions, updates its in-memory store, then acks. Invalid messages go to the dead-letter queue.
7. PHP authenticates to Django and forwards customer and status operations.

## Go status limits

Go keeps service status in memory in a single process. After a restart, `GET /health/?service_id=` returns `unknown` until a new event for that service is consumed. Running more than one Go instance is not supported, because each process would keep a separate in-memory store.

## RabbitMQ outage check

On the local Compose stack, RabbitMQ was stopped and a service status was changed. The API returned success, the Outbox record stayed `pending`, and Go kept the previous status. After RabbitMQ started again, the publisher sent the event and Go showed the new status.

## Access control

Customers do not sign in. Only authenticated panel users can call Customer and Service APIs. Django enforces this on the backend.

`GET /api/v1/customers/{id}/services/` returns only services for that customer ID. A missing customer returns `404`.

## Slow API requests

1. Identify the slow method, path, and duration.
2. Reproduce the request against Django.
3. Check PostgreSQL query time and indexes.
4. Check for N+1 queries or oversized pages.
5. Check whether a status change is waiting on a row lock.
6. Check Redis latency. If Redis is unavailable, Django reads from PostgreSQL.

## Related documents

- `docs/database.md`
- `docs/performance-100k.md`
- `README.md`
