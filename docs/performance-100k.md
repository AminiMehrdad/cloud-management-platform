# 100,000-customer benchmark — 2026-12-24

**The current Compose stack passed the full service-list scan.** A fresh
isolated run on 2026-12-24 verified all 100,000 customers and all 100,000
services. The same run passed all 2,200 mixed requests. After 110 mixed PHP
status writes, Go immediately returned the new Django status for every
changed service.

This measures **stored customers**, not 100,000 simultaneous users. The highest
tested concurrency was 24 HTTP workers.

The stack under test has no RabbitMQ and no Outbox. PostgreSQL is the source
of truth. Go reads current service status from Django over HTTP. Redis caches
customer detail, service detail, and the service-type catalog.

## Current Compose run

### Setup and method

- Local Docker, 10 CPUs and 7.75 GiB RAM shared with the development stack.
- Source: `main` at `c88a7b7`, plus the uncommitted working tree that drops
  the unused `outbox_events` table and updates Swagger docs.
- Images (short IDs): frontend `c1f126ec2ad8`, backend `bb74c2ed7c9e`,
  Go `9dd633577d23`, PHP `4d97061a79ca`. PostgreSQL 16 and Redis 7.
  Image rebuild from Docker Hub timed out, so the run used the already
  built local images. Those images match the current Go, PHP, and backend
  behavior under test: Go reads Django, PHP calls Django, and status
  changes write history only.
- One isolated Compose project, `cmp-bench-a330380cf09c`, with its own
  network, database, cache, token volume, temporary credentials and
  loopback ports. PostgreSQL shared memory was 268,435,456 bytes. The
  temporary stack and its volumes were removed afterwards. The development
  stack was left running.
- Run window: 20:17:36–20:19:21 UTC. Times exclude teardown.
- Insert synthetic data through the Django ORM in batches of 2,000, then run
  `ANALYZE`. Each customer had one service and one initial history record.
  Types alternated between VPS and Cloud Server; every fifth service was
  suspended. Setup took 12.52 s. These are **not** HTTP creation times.
- A host Python client checked the HTML and JS/CSS downloads, logged in as one
  test manager and used the frontend Nginx proxy for Django requests. PHP used
  its own authenticated Django client. Go and PHP were called directly on their
  test ports. No browser rendering or concurrent login benchmark was performed.
- Timings include HTTP, response reading and JSON decoding. Percentiles use
  nearest rank on successful responses only. Throughput is validated successes
  per wall-clock second. Socket timeout: 10 s. No load-client retries in the
  measured phases. Setup, authentication, probes and polling are excluded.

### Full scan: 8 workers, 4,000 requests

Interleave `GET /api/v1/customers/` and `GET /api/v1/services/` for pages
1–2,000 with `ordering=id&page_size=50`. Check total counts, the expected
consecutive IDs, customer emails, service ownership and status on each page.

- 2,000/2,000 customer pages and 2,000/2,000 service pages succeeded.
- Verified all 100,000 customers and all 100,000 services in 36.57 s.
- Successful page p95: 55.45 ms for customers, 157.82 ms for services.
- PostgreSQL logged no `could not resize shared memory` errors.

### Mixed requests: 20 equally weighted operations

Each phase shuffled the same operation mix (seed 42) and ran without think
time. The phases used 10, 40 and 60 requests per operation respectively.
The list requests used 20 rows per page with default ordering.

- Django via Nginx: first and last pages of both lists, customer and service
  text searches, exact email filter, varying and repeated detail lookups for
  both entities, customer services, status history, type catalog and active filter.
- PHP: customer detail, customer services and a status change on a distinct
  active service.
- Go: readiness and `GET /health/?service_id=100000`. Service 100000 starts
  suspended, so a correct current-stack response is `service_status=suspended`.

All 2,200 responses passed the HTTP and payload checks. Values below are
**p50 / p95 / p99 in milliseconds** and successful requests per second.

- **1 worker · 200 requests:** 16.12 / 100.68 / 142.88 at 30.51/s
- **8 workers · 800 requests:** 30.98 / 157.74 / 175.98 at 165.38/s
- **24 workers · 1,200 requests:** 56.05 / 503.97 / 576.02 at 185.88/s

Going from 8 to 24 workers gained 12.4% throughput while p95 grew 3.2×.
At 24 workers PHP customer, service-list and write p95 were 602.26, 570.40
and 583.44 ms. Django customer search p95 was 246.71 ms, the last service
page 178.74 ms and Go status lookup 83.88 ms. The slowest individual
response was PHP customer detail at 628.38 ms. Investigate PHP request
queueing first; the measurements do not isolate the cause.

### Cache and Go status reads

- Redis `INFO stats` at the start of the mixed phase was
  `keyspace_hits:0` and `keyspace_misses:2`. At the end it was
  `keyspace_hits:549` and `keyspace_misses:223`.
- Ten additional status writes were bracketed by Django detail reads: the
  first read after each PHP write returned the new status.
- Immediately after the mixed phase, Go returned `suspended` for all 110
  services changed by PHP.
- For the 10 sequential probes, from the PHP response to the observed Go
  status, p50 / max were 24.5 / 26.1 ms. These include the Django detail
  read-back and the Go lookup. There is no Outbox poll interval.
- After `go-service` restart, `GET /health/?service_id=1` still returned
  `suspended`. Status comes from Django, not from Go process memory.
- At the end there were 100,120 history records, 120 services with
  `event_version=1` and status `suspended`, and 20,120 suspended services
  in total.

## Earlier shared-memory finding

On 2026-12-23, the same list scan failed at the PostgreSQL container default
of 64 MiB: 193 of 2,000 service pages returned HTTP 500, and PostgreSQL
logged `could not resize shared memory`. A 256 MiB run then verified every
row. That 64 MiB failure was not repeated on 2026-12-24. The current Compose
file still sets `postgres.shm_size` to 256 MiB because of that earlier result.

## Limits

This is a short local test, using Django `runserver` and PHP `-S`. It does
not establish production capacity, sustained availability, or performance
with uneven service ownership.
