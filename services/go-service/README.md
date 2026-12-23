# Go Service

Independent health API and RabbitMQ consumer for cloud service status.

This service does not connect to Django-owned PostgreSQL tables. Status values stay in memory in one process.

## Endpoints

- `GET /health/live/` returns `{"status":"ok"}`.
- `GET /health/ready/` checks RabbitMQ connectivity.
- `GET /health/` returns `{"status":"healthy"}`.
- `GET /health/?service_id=125` returns the last consumed status, or `unknown` if this process has not received an event for that service:

```json
{
  "status": "healthy",
  "service_id": 125,
  "service_status": "unknown"
}
```

Invalid `service_id` values return `400`.

## Events

The consumer reads `service.status_changed` from a durable queue. Duplicate `event_id` values and older `version` values are ignored. Invalid messages are rejected to the dead-letter queue.

## Run

```bash
cd services/go-service
export GO_SERVICE_RABBITMQ_URL='amqp://guest:guest@localhost:5672/'
go run ./cmd/server
```

## Test

```bash
cd services/go-service
go test ./...
```
