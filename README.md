# Cloud Management Platform

Web panel for managing customers and their cloud services.

## How the app runs

The easiest way to start the full app is Docker Compose.

1. Copy the example environment file:

```bash
cp .env.example .env
```

2. Open `.env` and replace the placeholder secrets. Set your own panel login in `PANEL_USERNAME` and `PANEL_PASSWORD`. Docker Compose uses those same values for the PHP and Go services.

3. Start every service:

```bash
docker compose -f infrastructure/docker/compose.yml --env-file .env up --build
```

If the build stops with `DeadlineExceeded` while loading image metadata, Docker could not reach Docker Hub in time. That is a network timeout. The Dockerfile line in the error is only the start of the image build. Retry the same command when the network is stable. If the images were already built, start the existing stack without rebuilding:

```bash
docker compose -f infrastructure/docker/compose.yml --env-file .env up -d
```

4. Wait until the containers are up. Startup order is:

- PostgreSQL and Redis start first.
- Django starts after PostgreSQL and Redis are healthy. It applies database migrations, creates the panel user if needed, then serves the API.
- The frontend, PHP service, and Go service start after Django is healthy.

5. Open the panel and sign in with `PANEL_USERNAME` and `PANEL_PASSWORD`:

http://localhost:5173

If that username already exists, Django leaves the existing password unchanged.

To stop the app:

```bash
docker compose -f infrastructure/docker/compose.yml --env-file .env down
```

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Django API | http://localhost:8000 |
| Swagger | http://localhost:8000/api/docs/ |
| Go health | http://localhost:8081/health/ |
| PHP API | http://localhost:8082 |

## What this project includes

- Django REST backend
- React frontend
- Redis cache
- Go health service that reads status from Django
- PHP customer/service API
- PostgreSQL
- Docker Compose

## API docs

Open Swagger after the stack is up:

http://localhost:8000/api/docs/

One Swagger page shows three definitions. Use the dropdown at the top:

| Definition | Schema URL | Server used by Try it out |
|---|---|---|
| Django | `/api/schema/` | `http://localhost:8000` |
| PHP | `/api/docs/php.yaml` | `http://localhost:8082` |
| Go Health | `/api/docs/go.yaml` | `http://localhost:8081` |

The source files for PHP and Go are `services/php-service/openapi.yaml` and `services/go-service/openapi.yaml`. Django serves those files so Swagger can load them from port `8000`.

### Django

Select **Django**. The page lists the existing panel APIs:

- `POST /api/v1/auth/login/`
- `POST /api/v1/auth/refresh/`
- `POST /api/v1/auth/logout/`
- `GET /api/v1/auth/me/`
- `GET` and `POST /api/v1/customers/`
- `GET`, `PATCH`, and `DELETE /api/v1/customers/{customer_id}/`
- `GET /api/v1/customers/{customer_id}/services/`
- `GET /api/v1/service-types/`
- `GET` and `POST /api/v1/services/`
- `GET /api/v1/services/{service_id}/`
- `POST /api/v1/services/{service_id}/status/`
- `GET /api/v1/services/{service_id}/status-history/`
- `GET /health/live/`

Customer and service APIs need a panel token. Log in first:

1. Open `POST /api/v1/auth/login/`.
2. Set header `X-Token-Delivery` to `body`.
3. Send `username` and `password` from `.env`.
4. Copy `access_token` from the response.
5. Click **Authorize**, paste only the token value, then **Authorize** and **Close**.

Refresh and logout also require `X-Token-Delivery: body` when you send the refresh token in JSON. Login and refresh do not need Authorize.

### PHP

Select **PHP**. Every PHP endpoint requires header `X-API-Key`.

1. Click **Authorize**.
2. Paste only the `PHP_SERVICE_API_KEY` value from `.env`.
3. Click **Apply credentials**, then **Close**.
4. Open a path, click **Try it out**, then **Execute**.

Do not paste a Django access token here. PHP uses its own API key. After the key is accepted, PHP signs in to Django with `PANEL_USERNAME` and `PANEL_PASSWORD`.

`POST /services/{service_id}/status/` changes status. Use `{"status":"active"}` or `{"status":"suspended"}`. A missing or invalid key returns `401`.

### Go Health

Select **Go Health**. This definition is only the health API. It does not create customers or change service status.

- `GET /health/live/` reports that the process is running.
- `GET /health/ready/` checks that Django is reachable.
- `GET /health/` reports process health.
- `GET /health/?service_id=` reads the current Django status of that service.

These Go endpoints currently require no caller API key or token, so Authorize is not used.

## Check Go and PHP

Go reads the current service status from Django. After a restart, `GET /health/?service_id=` still returns the status stored in PostgreSQL. Go health endpoints currently require no caller key or token.

PHP endpoints require header `X-API-Key` matching `PHP_SERVICE_API_KEY`. This includes `POST /services/{service_id}/status/`. A missing or invalid key returns `401`.

```bash
curl http://localhost:8081/health/
curl 'http://localhost:8081/health/?service_id=1'
curl -H "X-API-Key: $PHP_SERVICE_API_KEY" http://localhost:8082/customers/1/
curl -H "X-API-Key: $PHP_SERVICE_API_KEY" http://localhost:8082/customers/1/services/
```

Change a service status in the panel or through PHP, then query Go again. The new status should appear. Access control details are in `docs/architecture.md`.

## Local run without Docker

Start PostgreSQL and Redis first. After Django migrations, create the panel user with:

```bash
python manage.py ensure_panel_user
```

Then run each service as described in its own notes. See `services/go-service/README.md` and `services/php-service/README.md`.

## Secrets and Git

Do not commit `.env` files or real passwords. Database, Redis, panel login, PHP API keys, and signing keys must stay in environment variables.

## Documentation

- `ARCHITECTURE.md`
- `docs/architecture.md`
- `docs/database.md`
- Swagger for Django, PHP, and Go Health: http://localhost:8000/api/docs/
- `docs/performance-100k.md`
- `services/go-service/README.md`
- `services/php-service/README.md`

## AI tools

This project was built with Cursor as an AI coding assistant. The candidate remains responsible for the submitted code, architecture, and defense.
