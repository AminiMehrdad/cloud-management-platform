# Cloud Management Platform

A monorepo for a cloud service and customer management platform.

> **Status:** Django backend APIs, the React frontend, the Go health service, the PHP Django client API, and local Docker Compose are implemented. CI remains planned.

## Project Purpose

The platform manages two core business entities:

- **Customer** — customer identity and contact details (`ID`, first name, last name, email, phone number, registration date).
- **Service** — cloud services associated with a customer (`ID`, service name, service type, status: `active` or `suspended`, customer ID, creation date). A customer can have multiple services.

## Technology Stack

- **Frontend:** React + TypeScript
- **Backend:** Python + Django REST Framework
- **Database:** PostgreSQL
- **Cache:** Redis
- **Message Broker:** RabbitMQ
- **Additional Service (Health / Events):** Go
- **Additional Service (REST Client Module):** PHP
- **Infrastructure & Workflow:** Docker, Git

## Repository Structure

```text
cloud-management-platform/
├── frontend/                   # React + TypeScript web application
├── backend/                    # Django REST Framework core backend
├── services/
│   ├── go-service/             # Go health API
│   └── php-service/            # PHP service communicating with Django via REST APIs
├── infrastructure/
│   ├── docker/                 # Dockerfiles and Compose configuration
│   └── scripts/                # Operational helper scripts
├── docs/                       # Architecture, database, and API documentation
├── README.md
├── .env.example                # Example environment variables (placeholders only)
└── .gitignore
```

## Git

Source code is managed with Git. Use a feature branch for development. Do not commit `.env` files, private keys, or real credentials.

## Secrets

- Copy `.env.example` to `.env` and replace placeholder values before running the stack.
- `.env` is gitignored. Never commit database passwords, Django secrets, JWT signing keys, broker passwords, or PHP credentials.
- `.env.example` contains fake development placeholders only.
- Frontend `VITE_` values are public. Never put backend secrets in React code or `VITE_` variables.

## Run with Docker Compose

Requirements: Docker and Docker Compose.

```bash
cp .env.example .env
docker compose -f infrastructure/docker/compose.yml --env-file .env up --build
```

Services:

| Service | URL |
|---|---|
| React frontend | http://localhost:5173 |
| Django API | http://localhost:8000 |
| Django liveness | http://localhost:8000/health/live/ |
| Go health | http://localhost:8081/health/live/ |
| PHP API | http://localhost:8082 |
| RabbitMQ management | http://localhost:15672 |

The frontend container serves the built React app and proxies `/api` to Django, so cookie-mode authentication stays same-origin.

Create a local panel user after the backend is healthy. Replace the password with your own local value:

```bash
docker compose -f infrastructure/docker/compose.yml --env-file .env exec backend python manage.py shell -c "from accounts.models import User; User.objects.create_user(username='manager', email='manager@example.com', password='choose-a-local-password', role='manager')"
```

Then sign in at http://localhost:5173. To let the PHP service call Django, set `PHP_DJANGO_USERNAME` and `PHP_DJANGO_PASSWORD` in `.env` to that panel user and recreate the PHP container.

Stop the stack:

```bash
docker compose -f infrastructure/docker/compose.yml --env-file .env down
```

## Local development without Docker

These commands assume PostgreSQL, Redis, and RabbitMQ are already running and that backend, PHP, and Go environment variables are exported from `.env`.

### Django

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

### React

```bash
cd frontend
npm install
npm run dev
```

The Vite server runs at `http://localhost:5173` and proxies `/api` to Django at `http://localhost:8000`.

### Go

```bash
cd services/go-service
go run ./cmd/server
```

### PHP

```bash
cd services/php-service
composer install
php -S 127.0.0.1:8082 -t public public/router.php
```

PHP requests require header `X-API-Key`. Django must already be running.

## Documentation

- `docs/architecture.md`
- `docs/database.md`
- `docs/api/API-CONTRACT.md`
- `docs/api/PHP-SERVICE.md`
