# 100,000-customer benchmark — 2026-12-23

**The default stack failed the full service-list scan.** At the local PostgreSQL
container's 64 MiB shared-memory limit, 193 of 2,000 service pages returned HTTP
500 (9.65%). With a 256 MiB limit in a fresh test stack, the same scan verified
all 100,000 customers and all 100,000 services without errors. Both runs passed
all 2,200 mixed requests and 120 event checks per run.

This measures **stored customers**, not 100,000 simultaneous users. The highest
tested concurrency was 24 HTTP workers. The 256 MiB setting was experimental;
the project's Compose file has not been changed.

## Setup and method

- Local Docker, 10 CPUs and 7.75 GiB RAM shared with the development stack.
  Source baseline `3fb5ef9` plus the local frontend spacing changes. Prebuilt
  images (short IDs): frontend `3d56453484ea`, backend and Outbox `1725d4bf8884`,
  Go `d23f07fc6800`, PHP `4799dcd57260`. PostgreSQL 16, Redis 7, RabbitMQ 3.13.
- Two separate Compose projects based on `infrastructure/docker/compose.yml`,
  each with its own network, database, cache, queues, token volume, temporary
  credentials and loopback ports. Only the PostgreSQL shared-memory limit was
  deliberately varied. Both temporary stacks and their volumes were removed.
- Run A: `cmp-bench-744c7ef22634`, 17:46:13–17:48:12 UTC. Run B:
  `cmp-bench-abc848105d67`, 17:48:40–17:50:42 UTC. Times exclude teardown.
- Per run: insert synthetic data through the Django ORM in batches of 2,000,
  then run `ANALYZE`. Each customer had one service and one initial history
  record. Types alternated between VPS and Cloud Server; every fifth service
  was suspended. Setup took 12.96 s (A) and 13.54 s (B). These are **not**
  HTTP creation times.
- A host Python client checked the HTML and JS/CSS downloads, logged in as one
  test manager and used the frontend Nginx proxy for Django requests. PHP used
  its own authenticated Django client. Go and PHP were called directly on their
  test ports. No browser rendering or concurrent login benchmark was performed.
- Timings include HTTP, response reading and JSON decoding. Percentiles use
  nearest rank on successful responses only. Throughput is validated successes
  per wall-clock second. Socket timeout: 10 s. No load-client retries in the
  measured phases. Setup, authentication, probes and polling are excluded.

## Full scan: 8 workers, 4,000 requests per run

Interleave `GET /api/v1/customers/` and `GET /api/v1/services/` for pages
1–2,000 with `ordering=id&page_size=50`. Check total counts, the expected
consecutive IDs, customer emails, service ownership and status on each page.

- **A · 64 MiB:** 2,000/2,000 customer pages and 1,807/2,000 service pages.
  Verified 100,000 customers and 90,350 services in 36.97 s. The remaining
  9,650 services were not verified by this scan; errors do not imply data loss.
  Successful page p95: 64.96 ms for customers, 167.97 ms for services.
- **B · 256 MiB:** 2,000/2,000 pages of each type. Verified all 200,000 rows
  in 38.18 s. Successful page p95: 64.16 ms for customers, 162.63 ms for services.

PostgreSQL logged `could not resize shared memory segment ... No space left on
device` in A. No such resize errors appeared in B. This points to shared-memory
pressure, not a missing record. One repeat does not establish the minimum safe
limit. Recheck `shm_size: 256m` for `postgres` under sustained load before
adopting it. Do not use the shorter elapsed time of the failed scan as a win.

## Mixed requests: 20 equally weighted operations

Each phase shuffled the same operation mix (seed 42) and ran without think
time. The phases used 10, 40 and 60 requests per operation respectively.
The list requests used 20 rows per page with default ordering.

- Django via Nginx: first and last pages of both lists, customer and service
  text searches, exact email filter, varying and repeated detail lookups for
  both entities, customer services, status history, type catalog and active filter.
- PHP: customer detail, customer services and a status change on a distinct
  active service. Go: readiness and status lookup for a service with no event.

All responses passed the HTTP and payload checks in both runs. Values below
are **p50 / p95 / p99 in milliseconds** and successful requests per second.

- **1 worker · 200 requests:** A 16.08 / 97.03 / 149.46 at 30.74/s;
  B 16.51 / 95.63 / 149.35 at 30.71/s.
- **8 workers · 800 requests:** A 32.65 / 160.96 / 177.35 at 162.30/s;
  B 29.33 / 156.14 / 172.38 at 170.06/s.
- **24 workers · 1,200 requests:** A 52.39 / 552.62 / 647.41 at 179.50/s;
  B 51.79 / 546.39 / 632.32 at 180.86/s.

In B, going from 8 to 24 workers gained only 6.4% throughput while p95 grew
3.5×. At 24 workers PHP customer, service-list and write p95 were 646.56,
624.32 and 623.73 ms. Django customer search reached 252.08 ms, the last
service page 225.19 ms and Go status lookup 8.64 ms. The slowest individual
response was the active-service filter at 1,054.41 ms. Investigate PHP request
queueing first; the measurements do not isolate the cause.

## Cache and event delivery

- In each mixed run Redis recorded 438 additional hits and 222 additional
  misses (66.4% hits for this workload). Ten additional status writes per run
  were bracketed by Django detail reads: the first read after each PHP write
  returned the new status.
- Per run, all 110 mixed writes plus 10 sequential probes reached Go via
  Django, Outbox and RabbitMQ. At the end there were 100,120 history records,
  120 published events and zero pending. Both the main queue and dead-letter
  queue reported zero ready and zero unacknowledged messages.
- For the 10 probes, from PHP response to observed Go status, p50 / max were
  2.000 / 2.070 s (A) and 1.953 / 2.080 s (B). These include the Django
  read-back and polling at roughly 100 ms intervals. The publisher polls every
  2 s. These figures are not RabbitMQ transport latency alone.

This is a short local test, one run per configuration, using Django `runserver`
and PHP `-S`. It does not establish production capacity, sustained availability,
performance with uneven service ownership, or delivery of 100,000 events.
