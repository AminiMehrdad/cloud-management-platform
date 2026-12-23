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
| `PHP_DJANGO_USERNAME` | Django panel username used by this service |
| `PHP_DJANGO_PASSWORD` | Django panel password used by this service |
| `PHP_SERVICE_API_KEY` | Shared key required on incoming PHP API requests |
| `PHP_HTTP_TIMEOUT_SECONDS` | Django request timeout, default `5` |
| `PHP_TOKEN_STORE_PATH` | Optional path for server-side refresh tokens |

PHP authenticates to Django with `POST /api/v1/auth/login/` and `X-Token-Delivery: body`. Refresh tokens stay in a local file under `var/` and are never returned to callers.

`PHP_DJANGO_USERNAME` and `PHP_DJANGO_PASSWORD` must be a real Django panel user. The placeholder values in `.env.example` will not log in. After creating that user, recreate the PHP container so it picks up the new environment.

## Run

```bash
cd services/php-service
composer install
export PHP_DJANGO_API_BASE_URL=http://localhost:8000/api/v1
export PHP_DJANGO_USERNAME='your-django-username'
export PHP_DJANGO_PASSWORD='your-django-password'
export PHP_SERVICE_API_KEY='replace-with-a-local-key'
php -S 127.0.0.1:8082 -t public public/router.php
```

## API

All endpoints require header `X-API-Key: <PHP_SERVICE_API_KEY>`.

- `GET /customers/{customer_id}/` — fetch one customer from Django
- `GET /customers/{customer_id}/services/` — list that customer's services
- `POST /services/{service_id}/status/` — change service status with `{"status":"active"|"suspended","reason":"..."}`

Invalid IDs and bodies are rejected before any Django call. The service never builds SQL.

## Tests

```bash
cd services/php-service
composer install
composer test
```
