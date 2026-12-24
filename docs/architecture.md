# Architecture

This project is a customer and cloud-service management panel.

## Components

| Component | Role |
|---|---|
| React frontend | User interface for customers and services |
| Django REST API | Business logic, authentication, validation, PostgreSQL access, and Swagger docs at `/api/docs/` |
| PostgreSQL | Source of truth for customers and services |
| Redis | Short-lived cache for customer details, service details, and the service-type catalog |
| Go service | Health API that reads current service status from Django |
| PHP service | Simple API that reads customers and changes service status through Django |
| Docker Compose | Local run of the full stack |

React, PHP, and Go do not write Django-owned tables. PHP and Go call Django HTTP APIs.

PHP and Go each have two authentication layers:

1. Incoming caller authentication on the PHP or Go endpoint.
2. Outgoing authentication from PHP or Go to Django.

These layers are independent. Django still requires a panel token on its own Customer and Service APIs.

## Data flow

1. Django creates the panel user from `PANEL_USERNAME` and `PANEL_PASSWORD` if that username does not exist. The panel user then signs in through Django.
2. React calls Django REST APIs with the access token.
3. Django validates input and reads or writes PostgreSQL. Cache entries are cleared with `transaction.on_commit`.
4. A real status change writes history in the same transaction. The current status stays in PostgreSQL.
5. A PHP caller must send `X-API-Key`. PHP then signs in to Django and forwards customer reads and status changes.
6. Go signs in to Django and reads the current service status when `GET /health/?service_id=` is called. The Go endpoint itself does not require a caller key or token.

## Access control

Customers do not sign in. Only authenticated panel users can call Django Customer and Service APIs. Django enforces this on the backend. A missing or invalid token returns `401`.

Panel roles:

- `admin` and `manager` can read and write
- `viewer` can only read

`GET /api/v1/customers/{id}/services/` returns only services for that customer ID. A missing customer returns `404`.

### PHP incoming authentication

Every PHP endpoint requires header `X-API-Key` matching `PHP_SERVICE_API_KEY`:

- `GET /customers/{customer_id}/`
- `GET /customers/{customer_id}/services/`
- `POST /services/{service_id}/status/`

A missing or invalid key returns `401` before PHP calls Django. Status change through PHP is included in this check.

PHP does not accept a Django JWT from the caller. After the API key is accepted, PHP signs in to Django with `PANEL_USERNAME` and `PANEL_PASSWORD`. Anyone who holds the PHP API key can perform those PHP operations with that panel role. The key is a shared service secret and must stay in environment variables.

### Go incoming authentication

Go health endpoints currently require no caller key or token:

- `GET /health/live/`
- `GET /health/ready/`
- `GET /health/`
- `GET /health/?service_id=`

`GET /health/?service_id=` returns the current Django status of that service. Go signs in to Django internally to read it. Anyone who can reach the Go port can request that status. Django still rejects the same status read when it is called directly without a panel token.

Go does not expose customer writes or status changes.

## API documentation

Django serves one Swagger UI at `/api/docs/`. The dropdown switches among three definitions:

| Definition | Schema | What it documents |
|---|---|---|
| Django | `/api/schema/` | Panel auth, customers, services, and Django liveness |
| PHP | `/api/docs/php.yaml` | PHP customer reads and service status changes |
| Go Health | `/api/docs/go.yaml` | Go health and optional current service status |

PHP and Go OpenAPI files are `services/php-service/openapi.yaml` and `services/go-service/openapi.yaml`. Django serves those files at `/api/docs/php.yaml` and `/api/docs/go.yaml`. Swagger itself does not replace service authentication: Django still needs a panel JWT, PHP still needs `X-API-Key`, and Go health currently stays open.

Go Health is only the health API. It does not create customers or change service status.

Swagger Try it out sends PHP and Go requests from the browser on `http://localhost:8000`. PHP and Go allow that origin so the page can read the responses.

## Slow API requests

1. Identify the slow method, path, and duration.
2. Reproduce the request against Django.
3. Check PostgreSQL query time and indexes.
4. Check for N+1 queries or oversized pages.
5. Check whether a status change is waiting on a row lock.
6. Check Redis latency. If Redis is unavailable, Django reads from PostgreSQL.

## Related documents

- `ARCHITECTURE.md`
- `docs/database.md`
- `docs/performance-100k.md`
- `README.md`
- Swagger: `http://localhost:8000/api/docs/`
