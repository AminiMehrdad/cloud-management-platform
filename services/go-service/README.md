# Go Service

Independent health and sample service-status API for the Cloud Management Platform.

This service does not connect to Django-owned PostgreSQL tables. Service status values in this first slice come from in-memory sample data.

## Endpoints

- `GET /health/live/` — process liveness. Returns `{"status":"ok"}`.
- `GET /health/ready/` — readiness, including RabbitMQ TCP connectivity. Returns `{"status":"ok"}` or HTTP 503 with `{"status":"unavailable"}`.
- `GET /health/` — scenario health API. Returns `{"status":"healthy"}`.
- `GET /health/?service_id=125` — returns sample status for one service:

```json
{
  "status": "healthy",
  "service_id": 125,
  "service_status": "active"
}
```

Invalid `service_id` values return `400`. Unknown IDs return `404`.

Sample IDs: `125` (`active`), `501` (`active`), `502` (`suspended`).

## Run

```bash
cd services/go-service
export GO_SERVICE_PORT=8081
export GO_SERVICE_ENV=development
export GO_SERVICE_RABBITMQ_URL='amqp://guest:guest@localhost:5672/'
go run ./cmd/server
```

Readiness stays unavailable until RabbitMQ is reachable.

## Test

```bash
cd services/go-service
go test ./...
```
