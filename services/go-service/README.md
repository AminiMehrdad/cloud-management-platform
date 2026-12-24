# Go Service

Independent health API that reads cloud service status from Django.

This service does not connect to Django-owned PostgreSQL tables. It signs in to Django and reads `GET /api/v1/services/{id}/`.

## OpenAPI

The endpoint list is in `openapi.yaml`. After the stack is up, open Swagger at `http://localhost:8000/api/docs/` and select **Go Health**. Django serves this file at `http://localhost:8000/api/docs/go.yaml`.

This definition is only the health API. It does not create customers or change service status. These endpoints currently require no caller API key or token, so Swagger Authorize is not used.

## Authentication

These endpoints currently require no caller API key or token. Go signs in to Django with `PANEL_USERNAME` and `PANEL_PASSWORD` only when it needs to read service status or check Django readiness.

## Endpoints

- `GET /health/live/` returns `{"status":"ok"}`.
- `GET /health/ready/` checks Django health.
- `GET /health/` returns `{"status":"healthy"}`.
- `GET /health/?service_id=125` returns the current Django status for that service:

```json
{
  "status": "healthy",
  "service_id": 125,
  "service_status": "active"
}
```

Invalid `service_id` values return `400`. A missing service returns `404`.

## Run

```bash
cd services/go-service
export GO_DJANGO_API_BASE_URL='http://localhost:8000/api/v1'
export PANEL_USERNAME='your-panel-username'
export PANEL_PASSWORD='your-panel-password'
go run ./cmd/server
```

## Test

```bash
cd services/go-service
go test ./...
```
