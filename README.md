# Cloud Management Platform

Web panel for managing customers and their cloud services.

## What this project includes

- Django REST backend
- React frontend
- Redis cache
- RabbitMQ for service status events
- Go health and event consumer service
- PHP customer/service API
- PostgreSQL
- Docker Compose
- README and short architecture/database notes

## Git

Source code is managed with Git. Do not commit `.env` files or real passwords.

## Secrets

Copy `.env.example` to `.env` and replace the placeholder values. `.env` is gitignored. Database, Redis, RabbitMQ, and signing keys must stay in environment variables, not in source code.

## Run with Docker Compose

```bash
cp .env.example .env
docker compose -f infrastructure/docker/compose.yml --env-file .env up --build
```

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Django API | http://localhost:8000 |
| Go health | http://localhost:8081/health/ |
| PHP API | http://localhost:8082 |
| RabbitMQ management | http://localhost:15672 |

Create a local panel user:

```bash
docker compose -f infrastructure/docker/compose.yml --env-file .env exec backend python manage.py shell -c "from accounts.models import User; User.objects.create_user(username='manager', email='manager@example.com', password='choose-a-local-password', role='manager')"
```

Stop the stack:

```bash
docker compose -f infrastructure/docker/compose.yml --env-file .env down
```

## Local run without Docker

Start PostgreSQL, Redis, and RabbitMQ first, then:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

```bash
cd frontend
npm install
npm run dev
```

```bash
cd services/go-service
go run ./cmd/server
```

```bash
cd services/php-service
composer install
php -S 127.0.0.1:8082 -t public public/router.php
```

## Documentation

- `docs/architecture.md`
- `docs/database.md`
