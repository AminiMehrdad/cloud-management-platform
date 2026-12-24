# Architecture and technical decisions

This note is the short version for review. Details are in `docs/architecture.md`, `docs/database.md`, and `docs/performance-100k.md`.

## What the system does

The panel manages customers and their cloud services. A customer can have many services. Each service is `active` or `suspended`. Customers do not sign in. Panel users do.

## Components

| Component | Role |
|---|---|
| React | Panel UI. Calls Django APIs. |
| Django REST | Business logic, auth, validation, PostgreSQL, Redis invalidation, Swagger. |
| PostgreSQL | Source of truth. |
| Redis | Short-lived cache only. |
| PHP | Reads customers and changes service status through Django HTTP APIs. |
| Go | Health API. With `service_id`, reads current status from Django. |
| Docker Compose | Local run of the full stack. |

React, PHP, and Go do not write Django tables.

## Main decisions

**Django owns the business data.** Customer and service rules, authorization, and database writes stay in Django. PHP and Go are HTTP clients of Django. They do not copy that logic or open PostgreSQL.

**REST is the only service communication.** An earlier design published status changes through Outbox and RabbitMQ, and Go kept status in memory. After a restart Go returned `unknown`. The current design is simpler: a status change writes PostgreSQL and history in one transaction, and Go reads the current row from Django. The unused `outbox_events` table was dropped.

**PostgreSQL is the source of truth. Redis is cache.** Redis stores customer detail, service detail, and the service-type catalog for a short TTL. After an update or status change, Django deletes the related keys after commit. If Redis is down, Django reads PostgreSQL.

**Auth is enforced on the backend.** Django uses JWT. Access tokens are not stored server-side. Refresh-token records live in PostgreSQL so rotation and reuse detection work. The React panel keeps the access token in memory and the refresh token in an `HttpOnly` cookie. Roles: `admin` and `manager` can write; `viewer` can only read.

**PHP and Go have separate incoming auth.** Every PHP endpoint requires `X-API-Key`. After that, PHP signs in to Django with the panel user. Go health currently requires no caller key or token. `GET /health/?service_id=` can return a service status to anyone who can reach the Go port. Django still rejects the same read without a panel token.

**Swagger is one page for three APIs.** `/api/docs/` switches among Django, PHP, and Go Health. Go Health is only the health API.

**100,000 customers stay in one PostgreSQL database.** Lists are paginated, queries are indexed, and related rows use `select_related`. Compose gives PostgreSQL 256 MiB of shared memory because a 64 MiB scan failed. Measured results are in `docs/performance-100k.md`.

## Request flow

1. The panel user signs in to Django.
2. React calls Django with the access token.
3. Django validates the request and reads or writes PostgreSQL.
4. PHP callers send `X-API-Key`. PHP then uses Django APIs.
5. Go health with `service_id` signs in to Django and returns the current status.

## How to review it

Start the stack from `README.md`, open http://localhost:5173, then open Swagger at http://localhost:8000/api/docs/.
