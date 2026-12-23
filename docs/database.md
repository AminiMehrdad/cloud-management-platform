# Database Design

This document is the official version 1 database design for the Cloud Management Platform. It describes the approved PostgreSQL schema and related design decisions. It is documentation only. Django models, migrations, and application code have not been created yet.

This design is aligned with `docs/architecture.md` and `docs/api/API-CONTRACT.md`. Event payload fields, queue names, retry limits, and dead-letter names belong in `docs/events.md` and are not defined here.

## Purpose and scope

The database stores authentication data for panel users, business data for customers and their cloud services, and pending domain events for reliable RabbitMQ publication.

In scope:

- Django custom authentication users
- Customers
- Service types
- Services
- Service status history
- Transactional Outbox for RabbitMQ

Out of scope for this version 1 design:

- Customer login accounts
- Customer-specific access assignments
- Soft deletion
- A general audit log

Those remaining items are listed later as future decisions.

Infrastructure boundaries:

- PostgreSQL is the primary database and the source of truth.
- Redis is used only for caching and temporary data.
- RabbitMQ is used for asynchronous events.
- Django owns Customer and Service data, status history, and Outbox records.
- Go and PHP must not directly access Django-owned database tables. They must use documented Django HTTP APIs.
- The `outbox-publisher` process is a Django application process. It may read and update Outbox records. It does not own Customer or Service business rules.

## Entity overview

The version 1 schema contains six application tables:

| Table | Purpose |
|---|---|
| `users` | Django custom authentication user for panel operators |
| `customers` | Business customer records |
| `service_types` | Lookup table for service types such as VPS and Cloud Server |
| `services` | Cloud services belonging to exactly one customer |
| `service_status_history` | Audit trail of service status changes |
| `outbox_events` | Transactional Outbox records for reliable domain-event publication |

Panel users and customers are separate entities. A panel user authenticates to the management platform. A customer is a business record and does not authenticate in version 1.

Django also manages its own authentication-related tables, such as groups, permissions, group membership, user permissions, and session or token-related tables required by the chosen Django authentication setup. Those tables are created and owned by Django. They are not redefined in this document.

## Table definitions

Recommended types below are the approved design. Exact Django field declarations will be created later during backend implementation.

### `users`

This table stores panel authentication accounts. The Django model must extend `AbstractUser`. `AUTH_USER_MODEL` must be configured before the first migration.

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `BIGSERIAL` | Yes | Primary key |
| `username` | `VARCHAR(150)` | Yes | Unique login name from `AbstractUser` |
| `email` | `VARCHAR(254)` | Yes | Unique operator email |
| `password` | `VARCHAR(128)` | Yes | Django password hash only |
| `first_name` | `VARCHAR(150)` | No | From `AbstractUser` |
| `last_name` | `VARCHAR(150)` | No | From `AbstractUser` |
| `role` | `VARCHAR(20)` | Yes | Application role: `admin`, `manager`, or `viewer` |
| `is_active` | `BOOLEAN` | Yes | Disable access without deleting history |
| `is_staff` | `BOOLEAN` | Yes | Django staff flag; not the application role |
| `is_superuser` | `BOOLEAN` | Yes | Django superuser flag; not the application role |
| `last_login` | `TIMESTAMPTZ` | No | Django auth field |
| `date_joined` | `TIMESTAMPTZ` | Yes | Account creation |
| `created_at` | `TIMESTAMPTZ` | Yes | Operational timestamp |
| `updated_at` | `TIMESTAMPTZ` | Yes | Operational timestamp |

`role` is an application-level authorization field. It must remain separate from `is_staff` and `is_superuser`. An Admin is not automatically a Django superuser.

Passwords must be stored only as Django password hashes.

### `customers`

Django owns this table. PostgreSQL is the source of truth.

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `BIGSERIAL` | Yes | Customer ID |
| `first_name` | `VARCHAR(100)` | Yes | |
| `last_name` | `VARCHAR(100)` | Yes | |
| `email` | `VARCHAR(254)` | Yes | Unique case-insensitively |
| `phone_number` | `VARCHAR(32)` | Yes | Not unique |
| `registration_date` | `DATE` | Yes | Business registration date |
| `created_at` | `TIMESTAMPTZ` | Yes | Row creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | Yes | Last update timestamp |

### `service_types`

Service types are stored in a separate lookup table rather than as a free-text field on `services`.

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `BIGSERIAL` | Yes | Primary key |
| `code` | `VARCHAR(50)` | Yes | Unique machine-readable code, for example `vps` |
| `name` | `VARCHAR(100)` | Yes | Unique display name, for example `VPS` |
| `is_active` | `BOOLEAN` | Yes | Allows a type to be retired without breaking existing services |

Initial values may include VPS and Cloud Server. Additional types can be added later without changing the `services` table structure.

### `services`

Django owns this table. A service belongs to exactly one customer. A customer can have multiple services.

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `BIGSERIAL` | Yes | Service ID |
| `name` | `VARCHAR(150)` | Yes | Service name |
| `service_type_id` | `BIGINT` | Yes | Foreign key to `service_types.id` |
| `status` | `VARCHAR(20)` | Yes | `active` or `suspended` only |
| `customer_id` | `BIGINT` | Yes | Foreign key to `customers.id` |
| `creation_date` | `DATE` | Yes | Business creation date |
| `created_at` | `TIMESTAMPTZ` | Yes | Row creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | Yes | Last update timestamp |

### `service_status_history`

This table records important service status changes.

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `BIGSERIAL` | Yes | Primary key |
| `service_id` | `BIGINT` | Yes | Foreign key to `services.id` |
| `old_status` | `VARCHAR(20)` | No | Null for the initial recorded status |
| `new_status` | `VARCHAR(20)` | Yes | `active` or `suspended` |
| `changed_by_id` | `BIGINT` | No | Foreign key to `users.id`. Nullable only so history can survive a later panel-user deletion |
| `changed_at` | `TIMESTAMPTZ` | Yes | Time of the change |
| `reason` | `TEXT` | No | Optional operator note |

API writes, including initial service creation and later status changes, must always set `changed_by_id` to the authenticated panel user. Direct inserts that omit `changed_by_id` are invalid application behavior.

The database field remains nullable only to preserve history if a panel user is deleted later. That later deletion, if allowed, sets `changed_by_id` to null. Version 1 prefers deactivating panel users instead of deleting them.

A status update on `services` and the matching insert into `service_status_history` must happen in one database transaction. When the status actually changes, the matching Outbox insert must happen in that same transaction.

### `outbox_events`

This table is the version 1 Transactional Outbox. Django owns it. It stores outgoing domain events in PostgreSQL so a committed status change is not lost if RabbitMQ is temporarily unavailable.

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `BIGSERIAL` | Yes | Primary key |
| `event_id` | `UUID` | Yes | Unique event identifier used by publishers and idempotent consumers |
| `event_type` | `VARCHAR(100)` | Yes | Version 1 allows only `service.status_changed` |
| `payload` | `JSONB` | Yes | Event payload to publish. Final payload fields belong in `docs/events.md` |
| `status` | `VARCHAR(20)` | Yes | Publication state: `pending` or `published` |
| `created_at` | `TIMESTAMPTZ` | Yes | Time the Outbox record was inserted |
| `published_at` | `TIMESTAMPTZ` | No | Null until RabbitMQ publisher confirmation |

A new record is inserted with `status = pending` and `published_at = null`. The record is marked `published` and given a `published_at` value only after RabbitMQ publisher confirmation.

The payload column stores the event body. This document does not define final payload fields, queue names, retry limits, or dead-letter names.

This table is not the Go consumer's processed-event store. Go must not write processed event identifiers into Django-owned tables.

## Relationships

```text
users 1 ──────────── * service_status_history
customers 1 ──────── * services
service_types 1 ──── * services
services 1 ───────── * service_status_history
outbox_events        independent event records; no foreign key to business tables
```

Primary keys:

- Every application table uses a surrogate `BIGSERIAL` primary key.

Foreign keys:

- `services.customer_id` references `customers.id`
- `services.service_type_id` references `service_types.id`
- `service_status_history.service_id` references `services.id`
- `service_status_history.changed_by_id` references `users.id`

`outbox_events` has no foreign key to `services`, `customers`, or `users`. The event payload carries the identifiers needed by consumers. This keeps Outbox publication independent of later business-row changes and avoids inventing payload fields in the schema.

One-to-many relationships:

- One customer has many services.
- One service type has many services.
- One service has many status-history rows.
- One panel user may be recorded on many status-history rows.

There is no many-to-many relationship in this design. A service cannot belong to more than one customer.

Django creates an index on each foreign key by default.

## Constraints and indexes

### Unique constraints

- `users.username`
- `users.email`
- `customers.email`, enforced case-insensitively, for example with a unique index on `LOWER(email)`
- `service_types.code`
- `service_types.name`
- `outbox_events.event_id`

`customers.phone_number` is not unique.

### Check constraints

- `users.role` must be `admin`, `manager`, or `viewer`
- `services.status` must be `active` or `suspended`
- `service_status_history.old_status` must be null, `active`, or `suspended`
- `service_status_history.new_status` must be `active` or `suspended`
- `outbox_events.event_type` must be `service.status_changed` in version 1
- `outbox_events.status` must be `pending` or `published`
- `outbox_events.published_at` must be null when `status` is `pending`
- `outbox_events.published_at` must be set when `status` is `published`

### Recommended indexes

- Unique index on `LOWER(customers.email)`
- `customers (last_name, first_name)`
- `customers (registration_date)`
- `services (customer_id)`
- `services (status)`
- `services (customer_id, status)`
- `services (service_type_id, status)`
- `services (creation_date)`
- `service_status_history (service_id, changed_at DESC)`
- `users (role)` if user listing by application role becomes common
- Unique index on `outbox_events (event_id)`
- Partial index on pending Outbox rows: `outbox_events (created_at, id) WHERE status = 'pending'`

The pending-event index supports efficient publisher lookup of unpublished rows in creation order. Combined with `SELECT ... FOR UPDATE SKIP LOCKED`, it allows multiple publishers to claim different pending batches without scanning published history.

Do not add indexes for every column. Indexes should support lookup, filter, join, and sort paths used by the APIs and by the Outbox publisher.

## Authentication and authorization

### Authentication

Django owns authentication and token issuance. The custom user model extends `AbstractUser` and must be configured through `AUTH_USER_MODEL` before the first migration. Changing the user model after migrations exist is a serious and avoidable risk.

Django continues to manage its built-in authentication, groups, and permissions. Application roles do not replace Django groups or permissions. They are an additional application-level field used by the product authorization rules.

`is_staff` and `is_superuser` remain Django flags. They must not be treated as synonyms for Admin, Manager, or Viewer. An application Admin does not have to be a Django superuser.

Customers do not authenticate in version 1.

### Initial authorization assumptions

The following rules are initial product assumptions for the first implementation. They are not permanent product policy.

- **Admin:** full application-level management permissions.
- **Manager:** can manage all customers and services.
- **Viewer:** read-only access.
- Customers do not sign in.
- All authenticated panel users currently operate against the full customer and service directory, according to role.
- There is no customer-specific assignment model in version 1.

Authorization must be enforced by Django. Frontend checks are not sufficient. Users must not access customer or service data they are not authorized to see.

Go and PHP must not connect to these tables. Protected business operations for those services must go through documented Django APIs.

## Deletion policy

Deletion is restricted so that business data and audit history are not removed accidentally.

| Relationship | Behavior | Reason |
|---|---|---|
| Delete a customer who still has services | Reject | Preserve referential integrity |
| Delete a service type that is still used | Reject | Preserve existing services |
| Delete a service that has status history | Reject | Preserve audit history |
| Deactivate a panel user | Keep the user row and history | History must remain attributable |
| Delete a panel user, if later allowed | Set `changed_by_id` to null | Keep history even if the actor row is removed |

Django `PROTECT` and PostgreSQL `ON DELETE RESTRICT` should be kept aligned. Cascading deletes from customers to services are not allowed.

Do not drop tables or delete business data without explicit approval. Prefer deactivating panel users with `is_active = FALSE` instead of deleting them. Deactivation preserves `service_status_history.changed_by_id`.

Outbox retention is unresolved. This document does not choose how long published Outbox rows are kept, or whether they are deleted.

## Performance considerations

### Suitability for 100,000 customers

100,000 customers is a modest PostgreSQL workload if queries are indexed and paginated. If each customer has a small number of services, the `services` table remains well within ordinary PostgreSQL capacity for this application.

The schema does not require sharding, extra databases, or additional infrastructure for this volume.

### Pagination

Customer and service list APIs must paginate results. Pages should stay small, for example 20 to 50 rows. Ordering should be stable, for example by name plus ID, or by ID.

Offset pagination is acceptable for the first implementation at this scale. Keyset pagination can be considered later if deep paging becomes a measured problem.

### N+1 query prevention

List and detail queries must avoid loading related rows one at a time.

Likely N+1 cases:

- Listing services and then loading each customer or service type separately
- Listing customers and then counting or fetching services per customer in a loop
- Listing status history and then loading `changed_by` for each row

Use Django `select_related` for foreign-key relationships and `prefetch_related` when a collection of related objects is actually needed. Apply authorization filters in the database query, not after fetching extra rows.

### Redis

Redis may later cache short-lived data such as a customer detail payload, the service-type catalog, or dashboard counts. Cache entries must be invalidated or expired when the underlying Django data changes. Redis must never become the source of truth.

### Outbox publisher lookup

Publishers must look up pending rows through the partial pending index rather than scanning the full Outbox table. Multiple publisher instances claim batches with row locks so they do not process the same pending row at the same time.

## Audit history

Service status changes are the initial audit requirement.

When a service is created:

1. Insert the `services` row.
2. Insert a `service_status_history` row with `old_status = null`, the created status, the authenticated panel user, timestamp, and `reason = null`.
3. Commit both writes in one database transaction.
4. Do not insert an `outbox_events` row. Service creation does not publish `service.status_changed` in version 1.

When a service status actually changes:

1. Load the service with `SELECT ... FOR UPDATE`.
2. Update `services.status` and `updated_at`.
3. Insert a `service_status_history` row with old status, new status, the authenticated panel user, timestamp, and reason.
4. Insert an `outbox_events` row with a unique `event_id`, `event_type = service.status_changed`, the event payload, `status = pending`, `created_at`, and `published_at = null`.
5. Commit the status update, history insert, and Outbox insert in one PostgreSQL transaction.
6. Do not overwrite previous history rows.

If the transaction fails, the status change, history row, and Outbox row must not remain committed.

If the requested status equals the current status, the request is a no-op. Do not update the service, do not insert history, and do not insert an Outbox record.

API writes must always set `service_status_history.changed_by_id` to the authenticated panel user. The column is nullable only so a later panel-user deletion can preserve the history row.

Deactivating a panel user must preserve history. The history row continues to reference that user.

The database history remains the audit record. The Outbox event is a notification, not a replacement for `service_status_history`.

## Transactional Outbox

Version 1 uses a Transactional Outbox so a committed status change can be published to RabbitMQ without making the API response wait for broker publication or Go consumption.

### Write rules

- Insert an Outbox record only when a service status actually changes.
- Do not insert an Outbox record for a no-op status update.
- Do not insert an Outbox record for service creation in version 1.
- Version 1 writes only `service.status_changed` events.
- The status update, history insert, and Outbox insert share one PostgreSQL transaction.

The Django API writes the Outbox row. It does not publish to RabbitMQ on the request path.

### Publication rules

A separate Django `outbox-publisher` process publishes pending records:

1. Claim a batch of pending rows.
2. Publish each claimed event to RabbitMQ with publisher confirms.
3. Mark a record `published` and set `published_at` only after broker confirmation.
4. Retry failed publishing safely. A failed publish leaves the record `pending`.

Multiple publisher instances may run at the same time. Claiming must use PostgreSQL row locking:

```sql
SELECT ...
FROM outbox_events
WHERE status = 'pending'
ORDER BY created_at, id
LIMIT 100
FOR UPDATE SKIP LOCKED;
```

`LIMIT 100` is only an illustrative example of bounded batch claiming. The actual batch size remains an unresolved implementation setting.

`SKIP LOCKED` lets one publisher skip rows already locked by another publisher. A crashed publisher releases its locks. Unmarked rows remain eligible for retry.

Because a publisher can crash after broker confirmation and before the published mark is committed, the same event can be published more than once. Duplicate publication is possible. Consumers must be idempotent. Go must not store processed event identifiers in Django-owned tables.

Holding database locks during broker I/O must stay bounded. Exact batch size, publish timeout, and retry interval remain unresolved. They must not weaken the confirm-then-mark rule.

RabbitMQ remains messaging infrastructure. PostgreSQL remains the source of truth for business data and for unpublished Outbox records.

## Future considerations

The following items are future decisions. They are not implemented features and are not part of the version 1 schema.

- **Customer-specific access assignments:** restrict some panel users to assigned customers instead of the full directory.
- **Soft deletion:** mark customers or services as deleted without removing rows.
- **General audit log:** record create, update, and delete actions beyond service status changes.

Any of these changes requires an explicit design decision, documentation updates, and new migrations. Existing migrations must not be edited after they have been applied.

## Unresolved Outbox decisions

These Outbox items remain open. This document does not choose them.

- Outbox retention policy for published records.
- Publisher batch size, publish timeout, and retry interval.
- Final `service.status_changed` payload fields. Those belong in `docs/events.md`.
- Queue names, retry limits, and dead-letter names. Those belong in `docs/events.md`.

## Open assumptions

These assumptions are accepted for the version 1 design and should be revisited if product requirements change:

- Customers do not authenticate.
- Customer email is unique case-insensitively.
- Phone number is required but not unique.
- Service type is managed through a lookup table.
- Service status has only two values: `active` and `suspended`.
- Application roles are global: Admin, Manager, and Viewer.
- Viewer access is read-only across customers and services.
- Manager access includes managing all customers and services.
- Admin has full application-level management permissions and is not automatically a Django superuser.
- Surrogate bigint primary keys are sufficient for version 1.
- Business dates use `DATE`; operational timestamps use `TIMESTAMPTZ`.
- Redis caching is not part of the version 1 database schema.
- The Transactional Outbox is part of the version 1 schema. RabbitMQ publication itself remains outside PostgreSQL and is performed by the `outbox-publisher` process.
- The remaining future items above are not part of the version 1 database implementation.
