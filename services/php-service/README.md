# PHP Service

Plain PHP API that reads and updates customer service data through documented Django HTTP APIs. It does not connect to PostgreSQL and does not verify JWTs.

## Requirements

- PHP 8.2+ with `curl`, `json`, and `mbstring`
- Composer
- Django API reachable at `PHP_DJANGO_API_BASE_URL`

## Configuration

Load values from the environment. Do not commit real credentials.

| Variable | Purpose |
|---|---|
| `PHP_SERVICE_PORT` | Local listen port, default `8082` |
| `PHP_DJANGO_API_BASE_URL` | Django base URL ending in `/api` or `/api/v1` |
| `PANEL_USERNAME` | Django panel username used by this service |
| `PANEL_PASSWORD` | Django panel password used by this service |
| `PHP_DJANGO_USERNAME` | Optional fallback username when `PANEL_USERNAME` is empty |
| `PHP_DJANGO_PASSWORD` | Optional fallback password when `PANEL_PASSWORD` is empty |
| `PHP_SERVICE_API_KEY` | Shared key required on incoming PHP API requests |
| `PHP_HTTP_TIMEOUT_SECONDS` | Django request timeout, default `5` |
| `PHP_TOKEN_STORE_PATH` | Optional path for server-side refresh tokens |

PHP authenticates to Django with `POST /api/v1/auth/login/` and `X-Token-Delivery: body`. Refresh tokens stay in a local file under `var/` and are never returned to callers.

This service signs in to Django with `PANEL_USERNAME` and `PANEL_PASSWORD`. Django creates that user on startup if it does not already exist. The placeholder values in `.env.example` must be replaced in `.env` before the first run.

## Run

```bash
cd services/php-service
composer install
export PHP_DJANGO_API_BASE_URL=http://localhost:8000/api/v1
export PANEL_USERNAME='your-panel-username'
export PANEL_PASSWORD='your-panel-password'
export PHP_SERVICE_API_KEY='replace-with-a-local-key'
php -S 127.0.0.1:8082 -t public public/router.php
```

## OpenAPI

The endpoint list is in `openapi.yaml`. After the stack is up, open Swagger at `http://localhost:8000/api/docs/` and select **PHP**. Django serves this file at `http://localhost:8000/api/docs/php.yaml`.

Every PHP path in Swagger needs the API key:

1. Click **Authorize**.
2. Paste only the `PHP_SERVICE_API_KEY` value.
3. Click **Apply credentials**, then **Close**.
4. Use **Try it out** on the selected path.

A Django access token is not used on this definition.

## API

All endpoints require header `X-API-Key: <PHP_SERVICE_API_KEY>`. A missing or invalid key returns `401` before any Django call. Callers do not send a Django JWT to PHP. After the key is accepted, PHP signs in to Django with the configured panel user.

- `GET /customers/{customer_id}/` — fetch one customer from Django
- `GET /customers/{customer_id}/services/` — list that customer's services
- `POST /services/{service_id}/status/` — change service status with `{"status":"active"|"suspended","reason":"..."}`

Status change uses the same API key check as the read endpoints. Invalid IDs and bodies are rejected before any Django call. The service never builds SQL.

## Tests

```bash
cd services/php-service
composer install
composer test
```
