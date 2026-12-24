# Database Design

PostgreSQL stores panel users, customers, and services. Django is the only application that reads or writes these tables.

## 1. Tables

### `customers`

| Column | Notes |
|---|---|
| `id` | Customer ID |
| `first_name` | |
| `last_name` | |
| `email` | Unique, case-insensitive |
| `phone_number` | |
| `registration_date` | |

### `services`

| Column | Notes |
|---|---|
| `id` | Service ID |
| `name` | |
| `service_type_id` | VPS, Cloud Server, and similar types |
| `status` | `active` or `suspended` |
| `event_version` | Incremental counter updated on each real status change |
| `customer_id` | Owner customer |
| `creation_date` | |

Supporting tables:

- `service_types` — lookup values for service type
- `service_status_history` — record of status changes
- `outbox_events` — unused leftover table from the previous event publisher
- `users` and refresh-token tables — panel login

Redis is a cache only. It is not a source of Customer or Service records.

## 2. Customer and service relationship

A customer can have many services. A service belongs to exactly one customer.

```text
customers 1 ──────── * services
service_types 1 ──── * services
```

`services.customer_id` is a foreign key to `customers.id`. A customer with services cannot be deleted.

## 3. Performance at 100,000 customers

100,000 customers is a normal PostgreSQL size if queries are indexed and paginated.

- List APIs use `page` and `page_size` with a maximum of 50.
- Indexes exist on customer name, registration date, `services.customer_id`, and service status.
- Nested service lists filter by `customer_id` in SQL.
- Related customer and service-type rows are loaded with `select_related`.
- Redis caches customer detail, service detail, and the service-type catalog for a short TTL.

The local Compose stack gives PostgreSQL 256 MiB of shared memory. A full list scan of 100,000 customers and 100,000 services failed at the container default of 64 MiB. Details are in `docs/performance-100k.md`.

Sharding or extra databases are not required for this volume.
