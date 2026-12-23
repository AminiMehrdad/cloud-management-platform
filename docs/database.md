# Database Design

This document describes the implemented PostgreSQL schema for the Cloud Management Platform. Django owns the schema and is the only application that reads or writes these tables.

PostgreSQL is the source of truth. Redis is cache only. RabbitMQ is messaging only. Go and PHP must use documented Django HTTP APIs and must not connect to these tables.

## 1. Table structure

The application schema contains these tables:

| Table | Purpose |
|---|---|
| `users` | Panel operator accounts |
| `refresh_token_families` | Refresh-token families for JWT rotation and reuse detection |
| `refresh_tokens` | Issued refresh tokens |
| `customers` | Business customer records |
| `service_types` | Lookup table for service types such as VPS and Cloud Server |
| `services` | Cloud services, each belonging to exactly one customer |
| `service_status_history` | Audit trail of service status changes |
| `outbox_events` | Transactional Outbox records for RabbitMQ publication |

Panel users and customers are separate. A panel user signs in to the management platform. A customer is a business record and does not authenticate.

Django also creates its built-in authentication tables, such as groups and permissions. Those tables are owned by Django and are not redefined here.

### `users`

The custom user model extends Django `AbstractUser`. Passwords are stored only as Django password hashes.

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `BIGSERIAL` | Yes | Primary key |
| `username` | `VARCHAR(150)` | Yes | Unique login name |
| `email` | `VARCHAR(254)` | Yes | Unique operator email |
| `password` | `VARCHAR(128)` | Yes | Django password hash |
| `first_name` | `VARCHAR(150)` | No | |
| `last_name` | `VARCHAR(150)` | No | |
| `role` | `VARCHAR(20)` | Yes | `admin`, `manager`, or `viewer` |
| `is_active` | `BOOLEAN` | Yes | Disable access without deleting history |
| `is_staff` | `BOOLEAN` | Yes | Django staff flag; not the application role |
| `is_superuser` | `BOOLEAN` | Yes | Django superuser flag; not the application role |
| `last_login` | `TIMESTAMPTZ` | No | |
| `date_joined` | `TIMESTAMPTZ` | Yes | |
| `created_at` | `TIMESTAMPTZ` | Yes | |
| `updated_at` | `TIMESTAMPTZ` | Yes | |

`role` is separate from `is_staff` and `is_superuser`. An application Admin is not automatically a Django superuser.

### `refresh_token_families`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `UUID` | Yes | Primary key |
| `user_id` | `BIGINT` | Yes | Foreign key to `users.id` |
| `created_at` | `TIMESTAMPTZ` | Yes | |
| `revoked_at` | `TIMESTAMPTZ` | No | Set when the family is revoked |

### `refresh_tokens`

| Column | Type | Required | Notes |
|---|---|---|---|
| `jti` | `UUID` | Yes | Primary key |
| `user_id` | `BIGINT` | Yes | Foreign key to `users.id` |
| `family_id` | `UUID` | Yes | Foreign key to `refresh_token_families.id` |
| `issued_at` | `TIMESTAMPTZ` | Yes | |
| `expires_at` | `TIMESTAMPTZ` | Yes | |
| `revoked_at` | `TIMESTAMPTZ` | No | |
| `replaced_by_id` | `UUID` | No | Next token after rotation |

Refresh-token families are stored in PostgreSQL, not Redis.

### `customers`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `BIGSERIAL` | Yes | Customer ID |
| `first_name` | `VARCHAR(100)` | Yes | |
| `last_name` | `VARCHAR(100)` | Yes | |
| `email` | `VARCHAR(254)` | Yes | Unique case-insensitively |
| `phone_number` | `VARCHAR(32)` | Yes | Not unique |
| `registration_date` | `DATE` | Yes | Business registration date |
| `created_at` | `TIMESTAMPTZ` | Yes | |
| `updated_at` | `TIMESTAMPTZ` | Yes | |

### `service_types`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `BIGSERIAL` | Yes | Primary key |
| `code` | `VARCHAR(50)` | Yes | Unique machine-readable code, for example `vps` |
| `name` | `VARCHAR(100)` | Yes | Unique display name, for example `VPS` |
| `is_active` | `BOOLEAN` | Yes | Allows a type to be retired without breaking existing services |

### `services`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `BIGSERIAL` | Yes | Service ID |
| `name` | `VARCHAR(150)` | Yes | |
| `service_type_id` | `BIGINT` | Yes | Foreign key to `service_types.id` |
| `status` | `VARCHAR(20)` | Yes | `active` or `suspended` |
| `customer_id` | `BIGINT` | Yes | Foreign key to `customers.id` |
| `creation_date` | `DATE` | Yes | Business creation date |
| `created_at` | `TIMESTAMPTZ` | Yes | |
| `updated_at` | `TIMESTAMPTZ` | Yes | |

### `service_status_history`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `BIGSERIAL` | Yes | Primary key |
| `service_id` | `BIGINT` | Yes | Foreign key to `services.id` |
| `old_status` | `VARCHAR(20)` | No | Null for the initial recorded status |
| `new_status` | `VARCHAR(20)` | Yes | `active` or `suspended` |
| `changed_by_id` | `BIGINT` | No | Foreign key to `users.id` |
| `changed_at` | `TIMESTAMPTZ` | Yes | |
| `reason` | `TEXT` | No | Optional operator note |

API writes always set `changed_by_id` to the authenticated panel user. The column is nullable only so history can survive a later panel-user deletion.

### `outbox_events`

| Column | Type | Required | Notes |
|---|---|---|---|
| `id` | `BIGSERIAL` | Yes | Primary key |
| `event_id` | `UUID` | Yes | Unique event identifier |
| `event_type` | `VARCHAR(100)` | Yes | Version 1 allows only `service.status_changed` |
| `payload` | `JSONB` | Yes | Event payload |
| `status` | `VARCHAR(20)` | Yes | `pending` or `published` |
| `created_at` | `TIMESTAMPTZ` | Yes | |
| `published_at` | `TIMESTAMPTZ` | No | Set only after RabbitMQ publisher confirmation |

`outbox_events` has no foreign key to business tables. The payload carries the identifiers needed by consumers.

## 2. Customer and service relationship

A customer can have many services. A service belongs to exactly one customer.

```text
customers 1 ──────── * services
service_types 1 ──── * services
services 1 ───────── * service_status_history
users 1 ──────────── * service_status_history
users 1 ──────────── * refresh_token_families
refresh_token_families 1 ── * refresh_tokens
```

Foreign keys:

- `services.customer_id` references `customers.id`
- `services.service_type_id` references `service_types.id`
- `service_status_history.service_id` references `services.id`
- `service_status_history.changed_by_id` references `users.id`
- `refresh_token_families.user_id` references `users.id`
- `refresh_tokens.user_id` references `users.id`
- `refresh_tokens.family_id` references `refresh_token_families.id`

There is no many-to-many relationship between customers and services. A service cannot belong to more than one customer.

`GET /api/v1/customers/{customer_id}/services/` lists only services whose `customer_id` matches the path. If the customer does not exist, the API returns `404` and does not return another customer's services.

Deletion rules:

- A customer who still has services cannot be deleted.
- A service type that is still used cannot be deleted.
- A service that has status history cannot be deleted.
- Cascading deletes from customers to services are not allowed.
- Django uses `PROTECT` for these foreign keys.

## Constraints and indexes

Unique constraints:

- `users.username`
- `users.email`
- `customers.email`, enforced with unique index `customers_email_lower_uniq` on `LOWER(email)`
- `service_types.code`
- `service_types.name`
- `outbox_events.event_id`

Check constraints:

- `users.role` is `admin`, `manager`, or `viewer`
- `services.status` is `active` or `suspended`
- history status values are null/`active`/`suspended` as appropriate
- `outbox_events.event_type` is `service.status_changed`
- `outbox_events.status` is `pending` or `published`
- `published_at` is null when pending and set when published

Indexes used by current queries:

- `customers (last_name, first_name)`
- `customers (registration_date)`
- `services (customer_id)`
- `services (status)`
- `services (customer_id, status)`
- `services (service_type_id, status)`
- `services (creation_date)`
- `service_status_history (service_id, changed_at DESC)`
- partial index `outbox_events (created_at, id) WHERE status = 'pending'`

## Transactions

Related writes use one PostgreSQL transaction.

When a service is created:

1. Insert the `services` row.
2. Insert the initial `service_status_history` row with `old_status = null`.
3. Commit both writes together.
4. Do not insert an Outbox row. Service creation does not publish `service.status_changed`.

When a service status actually changes:

1. Load the service with `SELECT ... FOR UPDATE`.
2. Update `services.status`.
3. Insert `service_status_history`.
4. Insert a pending `outbox_events` row.
5. Commit all three writes together.

If the requested status equals the current status, the request is a no-op. No history row and no Outbox row are written.

The `outbox-publisher` process claims pending rows with `SELECT ... FOR UPDATE SKIP LOCKED` and marks a row `published` only after RabbitMQ confirmation.

## 3. Performance at 100,000 customers

100,000 customers is a modest PostgreSQL workload if queries stay indexed and paginated. If each customer has a small number of services, the `services` table remains within ordinary PostgreSQL capacity. Sharding, extra databases, and extra brokers are not required for this volume.

Current controls:

- List APIs paginate with `page` and `page_size`. Default page size is 20 and the maximum is 50.
- Customer, service, and nested customer-service queries use the indexes listed above.
- List and detail queries use `select_related` for customer, service type, and history actor so related rows are not loaded one at a time.
- Nested service lists filter in SQL with `customer_id`, not after loading every service.
- Redis caches customer detail, service detail, and the service-type catalog for 60 seconds. Writes invalidate the related keys. If Redis is unavailable, Django reads PostgreSQL.
- Offset pagination is acceptable at this scale. Keyset pagination can be considered later only if deep paging becomes a measured problem.

Do not add an index for every column. Add indexes only for measured lookup, filter, join, and sort paths.

## Out of scope

These items are not part of the current schema:

- Customer login accounts
- Customer-specific panel-user assignments
- Soft deletion
- A general audit log beyond service status history
