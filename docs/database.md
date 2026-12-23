# Database Design

This document is the official initial database design for the Cloud Management Platform. It describes the approved PostgreSQL schema and related design decisions. It is documentation only. Django models, migrations, and application code have not been created yet.

## Purpose and scope

The database stores authentication data for panel users and business data for customers and their cloud services.

In scope:

- Django custom authentication users
- Customers
- Service types
- Services
- Service status history

Out of scope for this initial design:

- Customer login accounts
- Customer-specific access assignments
- Soft deletion
- A general audit log
- A transactional outbox for RabbitMQ

Those items are listed later as future decisions.

Infrastructure boundaries:

- PostgreSQL is the primary database and the source of truth.
- Redis is used only for caching and temporary data.
- RabbitMQ is used for asynchronous events.
- Django owns Customer and Service data.
- Go and PHP must not directly access Django-owned database tables. They must use documented Django HTTP APIs.

## Entity overview

The initial schema contains five application tables:

| Table | Purpose |
|---|---|
| `users` | Django custom authentication user for panel operators |
| `customers` | Business customer records |
| `service_types` | Lookup table for service types such as VPS and Cloud Server |
| `services` | Cloud services belonging to exactly one customer |
| `service_status_history` | Audit trail of service status changes |

Panel users and customers are separate entities. A panel user authenticates to the management platform. A customer is a business record and does not authenticate in the initial version.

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
| `changed_by_id` | `BIGINT` | No | Foreign key to `users.id` |
| `changed_at` | `TIMESTAMPTZ` | Yes | Time of the change |
| `reason` | `TEXT` | No | Optional operator note |

A status update on `services` and the matching insert into `service_status_history` must happen in one database transaction.

## Relationships

```text
users 1 ──────────── * service_status_history
customers 1 ──────── * services
service_types 1 ──── * services
services 1 ───────── * service_status_history
```

Primary keys:

- Every application table uses a surrogate `BIGSERIAL` primary key.

Foreign keys:

- `services.customer_id` references `customers.id`
- `services.service_type_id` references `service_types.id`
- `service_status_history.service_id` references `services.id`
- `service_status_history.changed_by_id` references `users.id`

One-to-many relationships:

- One customer has many services.
- One service type has many services.
- One service has many status-history rows.
- One panel user may be recorded on many status-history rows.

There is no many-to-many relationship in the initial design. A service cannot belong to more than one customer.

Django creates an index on each foreign key by default.

## Constraints and indexes

### Unique constraints

- `users.username`
- `users.email`
- `customers.email`, enforced case-insensitively, for example with a unique index on `LOWER(email)`
- `service_types.code`
- `service_types.name`

`customers.phone_number` is not unique.

### Check constraints

- `users.role` must be `admin`, `manager`, or `viewer`
- `services.status` must be `active` or `suspended`
- `service_status_history.old_status` must be null, `active`, or `suspended`
- `service_status_history.new_status` must be `active` or `suspended`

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

Do not add indexes for every column. Indexes should support lookup, filter, join, and sort paths used by the APIs.

## Authentication and authorization

### Authentication

Django owns authentication and token issuance. The custom user model extends `AbstractUser` and must be configured through `AUTH_USER_MODEL` before the first migration. Changing the user model after migrations exist is a serious and avoidable risk.

Django continues to manage its built-in authentication, groups, and permissions. Application roles do not replace Django groups or permissions. They are an additional application-level field used by the product authorization rules.

`is_staff` and `is_superuser` remain Django flags. They must not be treated as synonyms for Admin, Manager, or Viewer. An application Admin does not have to be a Django superuser.

Customers do not authenticate in the initial version.

### Initial authorization assumptions

The following rules are initial product assumptions for the first implementation. They are not permanent product policy.

- **Admin:** full application-level management permissions.
- **Manager:** can manage all customers and services.
- **Viewer:** read-only access.
- Customers do not sign in.
- All authenticated panel users currently operate against the full customer and service directory, according to role.
- There is no customer-specific assignment model in the initial version.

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

## Audit history

Service status changes are the initial audit requirement.

When a service status changes:

1. Update `services.status`.
2. Insert a `service_status_history` row with old status, new status, `changed_by`, timestamp, and reason.
3. Commit both writes in one database transaction.
4. Do not overwrite previous history rows.

If the transaction fails, neither the status change nor the history row should remain committed.

Deactivating a panel user must preserve history. The history row continues to reference that user.

When RabbitMQ is added later, a status change may also publish an event. The database history remains the audit record. The event is a notification, not a replacement for `service_status_history`.

## Future considerations

The following items are future decisions. They are not implemented features and are not part of the initial schema.

- **Customer-specific access assignments:** restrict some panel users to assigned customers instead of the full directory.
- **Soft deletion:** mark customers or services as deleted without removing rows.
- **General audit log:** record create, update, and delete actions beyond service status changes.
- **Transactional outbox for RabbitMQ:** store outgoing events in PostgreSQL in the same transaction as the business write, then publish them asynchronously.

Any of these changes requires an explicit design decision, documentation updates, and new migrations. Existing migrations must not be edited after they have been applied.

## Open assumptions

These assumptions are accepted for the initial design and should be revisited if product requirements change:

- Customers do not authenticate.
- Customer email is unique case-insensitively.
- Phone number is required but not unique.
- Service type is managed through a lookup table.
- Service status has only two values: `active` and `suspended`.
- Application roles are global: Admin, Manager, and Viewer.
- Viewer access is read-only across customers and services.
- Manager access includes managing all customers and services.
- Admin has full application-level management permissions and is not automatically a Django superuser.
- Surrogate bigint primary keys are sufficient for the initial version.
- Business dates use `DATE`; operational timestamps use `TIMESTAMPTZ`.
- Redis caching, RabbitMQ publishing, and the future items above are not part of the initial database implementation.
