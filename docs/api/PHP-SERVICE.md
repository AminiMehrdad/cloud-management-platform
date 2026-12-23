# PHP Service API

This document records the public HTTP surface of `services/php-service`. Django remains the owner of Customer and Service business logic. The PHP service is a client of the Django REST contract in `docs/api/API-CONTRACT.md`.

## Boundaries

- PHP calls Django over HTTP. It does not read or write Django-owned tables.
- PHP authenticates to Django with username and password from environment variables, using `X-Token-Delivery: body`.
- PHP stores the Django refresh token as a server-side secret.
- PHP does not verify JWTs independently.
- Incoming PHP requests must send `X-API-Key`. This key is not a Django credential.
- Path IDs and request bodies are validated before any Django call. The service does not construct SQL.

## Authentication to the PHP service

- Header: `X-API-Key: <PHP_SERVICE_API_KEY>`
- Missing or invalid key: `401` with `authentication_failed`

## Endpoints

Error responses use the same envelope as Django: `{"error":{"code","message","details"}}`.

### `GET /customers/{customer_id}/`

Fetches one customer through `GET /api/v1/customers/{customer_id}/`.

- `customer_id` must be a positive integer.
- Success: `200` with the Django customer object.
- Errors: `400`, `401`, `403`, `404`, `502` if Django is unavailable.

### `GET /customers/{customer_id}/services/`

Lists services for one customer through `GET /api/v1/customers/{customer_id}/services/`.

- Optional query parameters: `page`, `page_size` (`page_size` maximum 50).
- Success: `200` with the Django paginated service list.
- Errors: `400`, `401`, `403`, `404`, `502`.

### `POST /services/{service_id}/status/`

Changes service status through `POST /api/v1/services/{service_id}/status/`.

Request JSON:

```json
{
  "status": "suspended",
  "reason": "Non-payment"
}
```

- `status` is required and must be `active` or `suspended`.
- `reason` is optional and must be at most 500 characters.
- Success: `200` with the Django service object.
- Errors: `400`, `401`, `403`, `404`, `502`.

Django still enforces role checks. A Viewer Django account configured for PHP can read customers and services and cannot change status.
