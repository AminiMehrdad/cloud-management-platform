# Architecture

This document records the version 1 architecture of the Cloud Management Platform.

Approved REST behavior is defined in `docs/api/API-CONTRACT.md`. The PostgreSQL schema is defined in `docs/database.md`. The PHP service public API is defined in `docs/api/PHP-SERVICE.md`. Event payload fields and queue names belong in `docs/events.md`. Until that file exists, this document records architectural event rules only.

Django APIs, the React frontend, the Go health service, the PHP Django client, and local Docker Compose are implemented. The RabbitMQ consumer path and CI remain later work.

## 1. System overview

The platform is a monorepo for managing panel users, customers, and the cloud services assigned to those customers.

Core entities:

- **Customer:** first name, last name, email, phone number, and registration date. Customers do not authenticate in version 1.
- **Service:** name, service type, status (`active` or `suspended`), customer, and creation date. A customer can have multiple services.

Synchronous communication uses REST. Asynchronous domain events use RabbitMQ. PostgreSQL is the source of truth. Redis is used only for caching and temporary data.

```mermaid
flowchart LR
  User[Panel user] --> React[React + TypeScript]
  PHPClient[PHP client] --> PHP[PHP service]
  HealthClient[External health check] --> Go[Go service]

  React -->|REST /api/v1| DjangoAPI[Django API]
  PHP -->|REST /api/v1| DjangoAPI

  DjangoAPI --> PG[(PostgreSQL)]
  DjangoAPI --> Redis[(Redis)]

  Publisher[outbox-publisher] --> PG
  Publisher -->|publisher confirms| MQ[RabbitMQ]
  MQ --> Go
```

The Django API writes Customer and Service data. A separate `outbox-publisher` process publishes pending Outbox records to RabbitMQ. Go consumes those events independently. The API response does not wait for Go to consume an event.

## 2. Component responsibilities and ownership boundaries

| Component | Responsibility | Ownership boundary |
|---|---|---|
| React + TypeScript | User interface, API calls, loading/error/empty states, usability form validation, and safe session handling | Does not own Customer or Service business rules and does not connect to PostgreSQL |
| Django API | Authentication, authorization, validation, Customer and Service logic, transactions, and Outbox writes | Sole owner of Customer and Service business logic and PostgreSQL business data |
| `outbox-publisher` | Claim pending Outbox records and publish them to RabbitMQ | Django application process using the Django image. It does not add new business rules |
| PostgreSQL | Persistent source of truth, including status history and Outbox records | Business data is written through Django processes |
| Redis | Cache and temporary data | Not the source of truth. Refresh-token families are not stored in Redis |
| RabbitMQ | Asynchronous messaging | Not a replacement for PostgreSQL |
| Go | Health API and RabbitMQ event consumption | Must not read or write Django-owned tables. Independent JWT verification is not part of version 1 |
| PHP | Integration through documented Django HTTP APIs | Must not duplicate Django business logic or connect to Django-owned tables |

Panel users are separate from Customer records. `is_staff` and `is_superuser` are Django flags. They are not application roles.

## 3. Communication flows

### React to Django

React calls Django REST APIs under `/api/v1/` through a dedicated API client. Protected requests send `Authorization: Bearer <access_token>`. React uses cookie token delivery. `X-Token-Delivery: cookie` is required on login, refresh, and logout, as defined in `docs/api/API-CONTRACT.md`. It is not required on ordinary protected Customer or Service API requests.

### PHP to Django

PHP calls the documented Django HTTP APIs and uses body token delivery. `X-Token-Delivery: body` is required on login, refresh, and logout, as defined in `docs/api/API-CONTRACT.md`. It is not required on ordinary protected Customer or Service API requests. PHP uses TLS outside local development. PHP maps Django errors to safe PHP responses and does not independently verify JWTs in version 1.

The PHP service exposes a small public API documented in `docs/api/PHP-SERVICE.md`: get a customer by ID, list that customer's services, and change a service status. Incoming requests require `X-API-Key`. PHP authenticates to Django with environment credentials and keeps the refresh token server-side. PHP validates IDs and bodies before calling Django and does not construct SQL.

### Django API to PostgreSQL

Django reads and writes with the ORM or parameterized queries. Related writes use database transactions. Service status changes use row locking as defined in `docs/api/API-CONTRACT.md`.

### Django API to Redis

Redis may cache short-lived data. After a Django data change, cache entries must be invalidated or expired. If Redis is unavailable, Django reads from PostgreSQL. Redis is not required as a source of Customer or Service records.

### Django Outbox to RabbitMQ

The Django API does not publish directly to RabbitMQ on the request path. After a real status change, the API writes an Outbox record in the same PostgreSQL transaction as the business write. The `outbox-publisher` process reads pending records and publishes them.

The API response does not wait for RabbitMQ publication, publisher confirmation, or Go consumption.

### RabbitMQ to Go

Go consumes only the event contract later documented in `docs/events.md`. A message is acknowledged only after successful handling. Go must not load Customer or Service rows from PostgreSQL in order to process an event.

Go must not store processed event identifiers in Django-owned tables. Durable deduplication must use a Go-owned storage mechanism or an idempotent downstream operation. The exact storage technology and schema remain unresolved. This architecture does not select a database or introduce a new infrastructure service for that purpose.

Recording an event as processed and applying its side effects must be coordinated safely. A crash must not mark an event processed before processing completes, because that could cause the event to be permanently skipped. If processing fails before completion, the event must remain eligible for retry or redelivery.

### External health checks to Go

External monitors call the approved Go health endpoints described in section 9.

## 4. Authentication and authorization

Django owns JWT issuance and validation. Django issues and verifies JWTs with PyJWT and HS256. Signing keys stay in backend environment variables. PHP and Go must not independently verify JWTs in version 1.

### Application roles

- **Admin:** all permissions for the APIs in the current contract. User-management APIs are out of scope.
- **Manager:** manage all customers and services, including status changes and allowed customer deletion.
- **Viewer:** read-only access.

Authorization is enforced by Django. Frontend checks are for usability only. In version 1, authenticated panel users operate against the full customer and service directory according to role. Customer-specific assignments are out of scope.

### Token delivery

- React keeps the access token in memory and sends it as a Bearer token. The refresh token is stored in an `HttpOnly` cookie with `Path=/api/v1/auth/`.
- PHP receives both tokens in JSON. The refresh token is a server-side secret.
- `X-Token-Delivery` selects `cookie` or `body` on the authentication endpoints where token delivery mode applies: `POST /api/v1/auth/login/`, `POST /api/v1/auth/refresh/`, and `POST /api/v1/auth/logout/`, as defined in `docs/api/API-CONTRACT.md`.
- `X-Token-Delivery` is not required on ordinary protected Customer or Service API requests.
- React continues to use cookie mode. PHP continues to use body mode.
- `X-Token-Delivery` is not authentication. On the endpoints that require it, missing or unsupported values return `400`. The mode is not inferred from `Origin`.

Access tokens last 15 minutes. Refresh tokens last 7 days. After a refresh-token family is revoked, already-issued access tokens remain valid until their 15-minute expiration.

Refresh rotation, reuse detection, logout, CSRF, and client single-flight refresh follow `docs/api/API-CONTRACT.md`.

## 5. Transactional Outbox design

Version 1 uses a Transactional Outbox so a committed status change is not lost if RabbitMQ is temporarily unavailable. The Outbox table is documented in `docs/database.md`.

### When an Outbox record is written

The only version 1 domain event is `service.status_changed`.

- Publish only when a service status actually changes.
- Do not write an Outbox record for a no-op status update.
- Service creation does not publish `service.status_changed` in version 1.
- No other domain event is part of version 1.

`POST /api/v1/services/{service_id}/status/` remains the only API that produces this event.

### Atomic write flow

For a real status change:

1. Django updates the service status.
2. Django inserts the status history record.
3. Django inserts an Outbox event record.
4. All three database operations happen in the same PostgreSQL transaction.
5. If any step fails, the transaction rolls back. No status change, history row, or Outbox row remains committed.

The same row-lock rules from `docs/api/API-CONTRACT.md` still apply:

1. Load the service with `SELECT ... FOR UPDATE`.
2. Read the locked status as `old_status`.
3. If the requested status equals the current status, commit no changes and return `200`. Do not insert history and do not insert an Outbox record.
4. Otherwise update `services.status` and `updated_at`, insert history, insert the Outbox record, and commit.

The database history remains the audit record. The event is a notification, not a replacement for `service_status_history`.

### Outbox record requirements

The Outbox table is the Django-owned PostgreSQL table `outbox_events`. Each record stores:

- a unique event identifier used for idempotent consumption
- the event type, currently only `service.status_changed`
- the payload needed to publish the event
- a pending or published state
- creation time
- publication time after broker confirmation, when published

Published records are marked only after broker confirmation.

### Publisher process

A separate Django process, `outbox-publisher`, publishes pending Outbox records:

1. Claim a batch of pending records.
2. Publish each claimed event to RabbitMQ using publisher confirms.
3. Mark a record published only after the broker confirms that publish.
4. Retry failed publishing safely.

The publisher reuses the Django application Docker image. Celery and other task frameworks are not used.

### Multiple publisher instances

Multiple `outbox-publisher` instances may run at the same time. Claiming must be safe under concurrency:

- Claim pending records in batches with PostgreSQL row locking.
- Use `SELECT ... FOR UPDATE SKIP LOCKED` so one publisher skips records already locked by another.
- A crashed publisher releases its locks. Unmarked records remain eligible for retry.

Because a publisher can crash after a successful broker confirm and before the published mark is committed, the same event can be published more than once. Duplicate delivery remains possible. Consumers must be idempotent.

Holding database locks during broker I/O must stay bounded. Exact batch size, publish timeout, and retry interval are unresolved implementation details. They must not weaken the confirm-then-mark rule.

## 6. Service status change sequence

```mermaid
sequenceDiagram
  participant Client as React or PHP
  participant API as Django API
  participant PG as PostgreSQL
  participant Pub as outbox-publisher
  participant MQ as RabbitMQ
  participant Go as Go consumer

  Client->>API: POST /api/v1/services/{id}/status/
  API->>API: Validate token and Manager or Admin role
  API->>PG: BEGIN and SELECT FOR UPDATE
  alt Requested status equals current status
    API->>PG: COMMIT with no history and no Outbox row
    API-->>Client: 200
  else Status actually changes
    API->>PG: Update services
    API->>PG: Insert service_status_history
    API->>PG: Insert pending Outbox record
    API->>PG: COMMIT
    API-->>Client: 200
    Pub->>PG: Claim pending Outbox rows with FOR UPDATE SKIP LOCKED
    Pub->>MQ: Publish service.status_changed
    MQ-->>Pub: Publisher confirm
    Pub->>PG: Mark published only after confirm
    MQ->>Go: Deliver message
    alt New event and processing succeeds
      Go->>Go: Record event_id and process
      Go->>MQ: ack
    else Duplicate delivery
      Go->>Go: event_id already processed
      Go->>MQ: ack without duplicate side effects
    else Transient failure
      Go->>MQ: retry
    else Permanent failure or retry limit
      Go->>MQ: dead-letter
    end
  end
```

The API returns after the PostgreSQL commit. It does not wait for the publisher or for Go.

## 7. RabbitMQ reliability and idempotency

Version 1 reliability requirements:

- The API commits business data and the Outbox record together.
- The publisher uses publisher confirms.
- An Outbox record is marked published only after broker confirmation.
- Failed publishing is retried safely. A failed publish leaves the record unpublished so it can be claimed again.
- Queues used for this event must be durable, and published messages must be persistent. Exact queue names remain unresolved until `docs/events.md`.
- Go uses manual acknowledgement after successful handling.
- Transient consumer failures are retried.
- Permanent failures, or retries that exceed a later-defined limit, go to a dead-letter queue.
- Go consumption is idempotent. On redelivery, the consumer acknowledges an already processed event without applying duplicate side effects.
- Go must not store processed event identifiers in Django-owned tables.
- Durable deduplication must use a Go-owned storage mechanism or an idempotent downstream operation.
- The exact Go idempotency storage technology and schema remain unresolved. This architecture does not select a database or introduce a new infrastructure service.
- Recording an event as processed and applying its side effects must be coordinated safely. A crash must not cause an event to be permanently skipped before processing completes.

Duplicate delivery can occur when:

- the publisher confirms a message, then crashes before marking the Outbox record published
- RabbitMQ redelivers a message after a consumer failure or lost acknowledgement

At-least-once delivery is the version 1 guarantee. Exactly-once delivery is not assumed.

The final event payload, queue names, retry limits, and dead-letter naming belong in `docs/events.md` and are not invented here.

## 8. Docker Compose architecture

Local development uses Docker Compose from `infrastructure/docker/compose.yml`. Production deployment, domains, TLS termination, and production secret management are not defined by this document.

### Compose services

Infrastructure:

- PostgreSQL
- Redis
- RabbitMQ, including the management port from `.env.example`

Application processes:

- Django API, example host port `8000`
- `outbox-publisher`, using the Django application image and a separate command
- React, example host port `5173`
- Go, example host port `8081`
- PHP, example host port `8082`

`outbox-publisher` is a separate application process. It is not a Celery worker.

### Dependencies

- Django API starts after PostgreSQL is healthy. Redis is optional for cache paths.
- Database migrations must run before the API serves traffic and before the publisher reads Outbox records.
- `outbox-publisher` starts after PostgreSQL and RabbitMQ are healthy.
- Go starts after RabbitMQ is available.
- PHP starts after the Django API is reachable.
- React starts after the Django API is reachable.

### Publisher health behavior

- **Liveness:** the publisher process is running.
- **Readiness:** PostgreSQL and RabbitMQ connections required for publishing are available.

If RabbitMQ is unavailable, the publisher should become unready and leave Outbox records pending. The Django API can still commit status changes and Outbox rows to PostgreSQL.

Publisher health endpoints or container healthcheck commands are implementation details for the later Docker work. This document does not add a Celery or extra monitoring stack.

## 9. Go health endpoints

The approved Go health endpoints are:

- `GET /health/live/`
- `GET /health/ready/`

Liveness checks whether the Go process is functioning.

Readiness checks whether Go can perform its required work, including RabbitMQ connectivity.

Health responses must not include secrets, credentials, connection strings, broker usernames, or other sensitive infrastructure details.

A minimal status body is sufficient, for example:

```json
{
  "status": "ok"
}
```

or, when unready:

```json
{
  "status": "unavailable"
}
```

These Go paths are independent of the Django `/api/v1/` contract.

## 10. Scalability, isolation, and slow requests

### 100,000 customers

About 100,000 customers is a modest PostgreSQL workload if queries are indexed and paginated. Sharding, extra databases, and additional brokers are not required for version 1. Details are in `docs/database.md`.

- List APIs use `page` and `page_size`. The default is 20 and the maximum is 50.
- Current indexes cover customer, service, nested service-list, history, and pending Outbox lookup paths.
- List and detail queries use `select_related` for related customer, service type, and history actor rows.
- Redis caches customer detail, service detail, and service types for 60 seconds and falls back to PostgreSQL if Redis is unavailable.
- The REST path does not wait for RabbitMQ publication or Go consumption.

### Preventing one customer from seeing another customer's data

Customers do not sign in. There is no customer portal and no customer credential that could be reused against another customer's records.

Protection is enforced as follows:

- Unauthenticated requests to Customer and Service APIs return `401`.
- Django checks the panel-user role on every protected endpoint. Viewer is read-only. Frontend checks are not sufficient.
- A customer or service is loaded by the ID in the path. A missing ID returns `404`.
- `GET /api/v1/customers/{customer_id}/services/` filters `services.customer_id` in SQL. It does not return another customer's services.
- Cache keys include the resource ID, for example `customer:detail:{id}` and `service:detail:{id}`.
- PHP validates IDs before calling Django and does not query PostgreSQL.
- Version 1 panel users operate against the full directory according to role. Customer-to-customer login isolation is therefore achieved by giving customers no login and by never treating a client-supplied customer identity as authorization.

If customers later receive their own accounts, Django must add customer-scoped authorization so one customer account cannot read another customer's ID.

### Diagnosing a slow API request

If some API requests become slow:

1. Identify the slow method, path, status code, and duration from the client or reverse-proxy timing.
2. Reproduce the same request against Django and, if the caller is PHP or React, determine whether the delay is in that client or in Django.
3. Inspect Django logs for the request. Do not log tokens, passwords, or unnecessary personal data.
4. Check PostgreSQL for slow queries and confirm the expected indexes are used, for example with `EXPLAIN`.
5. Check for N+1 queries, missing `select_related`, and `page_size` above the allowed maximum.
6. Check Redis latency, timeouts, and error fallback. A cache outage should increase database reads, not fail the request.
7. Check whether the slow path is a write that waits on row locks, such as a status change using `SELECT ... FOR UPDATE`.
8. If the complaint is a late status event rather than a slow HTTP response, inspect Outbox pending backlog, publisher confirms, and RabbitMQ queue depth separately from the REST path.

Request IDs are recommended for correlating those logs. They are not required to start this diagnosis.

## 11. Security boundaries

- Secrets are loaded from environment variables. `.env` is never committed. `VITE_` values are public.
- Backend secrets must not be exposed to React.
- Non-local service communication uses documented APIs and TLS. PHP and Go must not connect to Django-owned PostgreSQL tables.
- `outbox-publisher` is a Django process. It may connect to PostgreSQL and RabbitMQ. It must not expose those credentials.
- CORS is limited to trusted frontend origins and must allow credentials only for those origins. CORS must allow `X-Token-Delivery` and `X-CSRFToken`.
- Cookie-mode refresh and logout require CSRF protection. Business APIs use Bearer tokens and do not require CSRF.
- All external input is validated at the service boundary. SQL uses the ORM or parameterized queries.
- Least privilege: Viewer is read-only. PHP and Go call only documented APIs. Database roles should have no more privilege than the Django processes need. Exact database role design is not decided here.
- Logs and health responses must not contain passwords, tokens, keys, or unnecessary personal data.
- Go health endpoints must not expose sensitive infrastructure details.

## 12. Observability recommendations

Required by current project rules:

- Use structured logs.
- Do not log secrets, tokens, or unnecessary personal data.

Recommended for later implementation, without selecting a monitoring product:

- Propagate a request or correlation ID in Django, PHP, and Go. For events, also log the event identifier.
- Keep liveness separate from readiness.
- Monitor Outbox pending count, publisher confirm failures, queue depth, acknowledgement rate, retries, and dead-letter volume.
- Return API errors without stack traces.
- Record API duration and server-error rates.

No monitoring, tracing, or error-reporting product is selected by this document.

## 13. Decision classification

### Approved decisions

- Django owns Customer and Service logic and PostgreSQL business data.
- PostgreSQL is the source of truth. Redis is cache and temporary data. RabbitMQ is messaging.
- React and PHP use documented Django APIs. Go and PHP must not modify Django-owned tables.
- REST is used for synchronous communication. RabbitMQ is used for asynchronous events.
- The REST contract in `docs/api/API-CONTRACT.md` is approved.
- Django issues and verifies JWTs with PyJWT and HS256.
- Status changes use a transaction and `SELECT ... FOR UPDATE`.
- A no-op status update writes no history.
- Transactional Outbox is approved for version 1.
- Service status update, history insert, and Outbox insert happen in one PostgreSQL transaction.
- A separate `outbox-publisher` process publishes pending events with the Django application image.
- Celery and other task frameworks are not used.
- Publisher confirms are required.
- Outbox records are marked published only after broker confirmation.
- Failed publishing is retried safely.
- Multiple publisher instances are supported with `SELECT ... FOR UPDATE SKIP LOCKED`.
- Duplicate delivery remains possible. Consumers must be idempotent.
- The API response does not wait for Go consumption.
- `service.status_changed` is the only version 1 domain event.
- That event is published only for actual status changes.
- Service creation does not publish `service.status_changed` in version 1.
- Go health endpoints `GET /health/live/` and `GET /health/ready/` are approved.
- Liveness checks process health. Readiness checks required RabbitMQ connectivity.
- Health responses must not expose secrets or sensitive infrastructure details.
- Status history remains the audit record. The event is a notification.

### Recommendations

These items are recommended, not newly invented product requirements:

- Short-lived Redis caching for customer details, service details, and the service-type catalog, with PostgreSQL fallback.
- CSRF protection on cookie-mode login, as already noted in the API contract.
- Request IDs, separate liveness and readiness, and Outbox or queue monitoring after implementation.
- Durable queues, persistent messages, consumer retry, and dead-letter handling, with exact names deferred to `docs/events.md`.

### Unresolved questions

These items remain open. This document does not choose them.

1. Outbox published-record retention policy.
2. Publisher batch size, publish timeout, and retry interval.
3. Final `service.status_changed` payload, event version, queue names, retry limits, and dead-letter names. Those belong in `docs/events.md`.
4. Exact CSRF cookie issuance mechanism and whether cookie-mode login CSRF is enforced.
5. Additional PHP endpoints beyond the customer lookup, customer service list, and service status operations in `docs/api/PHP-SERVICE.md`.
6. Whether Django readiness should require Redis.
7. Database role design and connection-pool sizing.
8. Monitoring, tracing, and error-reporting tools.
9. Production deployment, domains, TLS termination, and production secrets.
10. Remaining API implementation details already listed in `docs/api/API-CONTRACT.md` section 16.
11. Go idempotency storage technology and schema. Go must not use Django-owned tables for processed event identifiers. This document does not select a database or add a new infrastructure service.

## 14. Related contracts

- `AGENTS.md`
- `docs/api/API-CONTRACT.md`
- `docs/api/PHP-SERVICE.md`
- `docs/database.md`
- `.env.example` for current example ports and token lifetimes
- `docs/events.md` will become the authoritative event contract when it is created

## 15. Remaining documentation

These documents are still outstanding:

- `docs/events.md`
- `docs/api/openapi.yaml`
- `docs/security.md`
- `docs/testing.md`
