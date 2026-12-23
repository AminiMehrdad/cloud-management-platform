# Project Progress and Roadmap

This document records the current state of the Cloud Management Platform and the remaining work required to complete the project. It describes planned work only. Items listed as remaining have not been implemented yet.

## 1. Project Overview

The Cloud Management Platform is a monorepo for managing customers and the cloud services assigned to them.

The system manages two core business entities:

- **Customer:** ID, first name, last name, email, phone number, and registration date.
- **Service:** ID, service name, service type, status (`Active` or `Suspended`), customer ID, and creation date.

A customer can have multiple services.

### Required technologies

- Frontend: React and TypeScript
- Backend: Python and Django REST Framework
- Database: PostgreSQL
- Cache: Redis
- Message broker: RabbitMQ
- Additional service: Go
- Additional service: PHP
- Development and deployment: Docker
- Version control: Git

### Required deliverables

The completed project is expected to include:

- A React and TypeScript user interface
- A Django REST Framework backend for customer, service, authentication, and authorization logic
- PostgreSQL as the persistent source of truth
- Redis for caching and temporary data
- RabbitMQ for asynchronous domain events
- A Go service for health and event-related operations
- A PHP service that calls documented Django HTTP APIs
- Docker-based local development
- API, event, architecture, security, and testing documentation

## 2. Architecture Overview

### Service responsibilities

- **React** provides the user interface. It calls backend APIs, displays loading and error states, validates forms, and manages authenticated user sessions safely.
- **Django REST Framework** is the primary backend. It owns customer and service business logic, authentication, authorization, input validation, database operations, and domain event publishing.
- **PostgreSQL** is the source of truth for persistent business data.
- **Redis** is used for caching and temporary data. It is not the primary database.
- **RabbitMQ** is used for asynchronous messaging. It is not a replacement for PostgreSQL.
- **Go** is an independent service. It provides a health API, performs service health and status operations defined by its contract, and consumes RabbitMQ events when required.
- **PHP** is an additional service that communicates with Django through documented HTTP APIs. It must not duplicate Django business logic.

### Data ownership

Django owns Customer and Service business data. PostgreSQL stores that data as the source of truth.

Go and PHP must not independently modify Django-owned business tables. Other services must not treat Redis or RabbitMQ as the owner of Customer or Service records.

### Service communication

- Synchronous request and response communication uses REST APIs.
- Asynchronous communication uses RabbitMQ events.
- React calls Django REST APIs.
- PHP calls documented Django HTTP APIs.
- Go exposes its own health API and consumes RabbitMQ events when required.
- API contracts belong in `docs/api/`.
- Event payloads and queue behavior belong in `docs/events.md`.

Django owns authentication and token issuance in the initial implementation. PHP and Go must use documented Django APIs for protected business operations. Independent JWT verification in Go or PHP is not part of the initial implementation unless it is explicitly approved.

## 3. Completed Work

The following work has been completed:

- Initial monorepo structure, including `frontend/`, `backend/`, `services/go-service/`, `services/php-service/`, `infrastructure/`, `docs/`, `.cursor/`, and `.github/workflows/`.
- Root `AGENTS.md` with project architecture, security, workflow, Git, and documentation rules.
- Root configuration files: `.gitignore`, `.env.example`, and `README.md`.
- Six project rules under `.cursor/rules/`:
  - `project.mdc`
  - `frontend.mdc`
  - `backend.mdc`
  - `go-service.mdc`
  - `php-service.mdc`
  - `security.mdc`
- Three project skills under `.cursor/skills/`:
  - `code-review`
  - `add-api-endpoint`
  - `add-rabbitmq-event`

### Git commits

- `a3f5157` — `chore: initialize monorepo structure`
- `cf70e0a` — `chore: configure repository defaults`
- `cf95180` — `chore: add project agent rules`
- `07db5d0` — `chore: add project agent skills`

## 4. Current Project Status

Repository scaffolding and agent instructions are ready.

The repository currently contains the monorepo directory layout, root configuration files, project rules, project skills, and this progress document once it is saved. Application directories still contain placeholders only.

Application implementation has not started.

The following have not been implemented yet:

- Docker and local container configuration
- Database schema and migrations
- Django REST APIs
- React application code
- Go service code
- PHP service code
- RabbitMQ publishers, consumers, and event contracts
- Automated application tests and CI workflows

`docs/architecture.md`, `docs/database.md`, `docs/events.md`, `docs/security.md`, `docs/testing.md`, and `docs/api/openapi.yaml` are listed in `AGENTS.md` but are not present yet.

## 5. Remaining Roadmap

Work should proceed in this order. Each item remains open until it is implemented, tested where applicable, and reviewed.

- [ ] **Architecture and technical documentation**
  - Add `docs/architecture.md`.
  - Record architectural decisions in `docs/decisions/` when needed.
  - Define initial API and event documentation locations in `docs/api/` and `docs/events.md`.

- [ ] **Database design**
  - Design the Customer and Service schema.
  - Document the design in `docs/database.md`.
  - Plan Django migrations without implementing unrelated features.

- [ ] **Docker and local development environment**
  - Add Docker configuration for local development.
  - Provide local runtime support for PostgreSQL, Redis, RabbitMQ, and the application services.
  - Keep secrets in environment variables and out of version control.

- [ ] **Django backend**
  - Implement authentication and authorization.
  - Implement Customer and Service models, serializers, services, and REST APIs.
  - Add validation, permissions, and database migrations.
  - Publish domain events according to the documented event contract.

- [ ] **React frontend**
  - Implement the TypeScript user interface for authentication, customers, and services.
  - Integrate with Django REST APIs through a dedicated API client.
  - Handle loading, empty, validation, and error states.

- [ ] **Go service**
  - Implement the health API and any contracted health or status operations.
  - Consume RabbitMQ events when required by the service contract.
  - Keep Go independent of Django-owned database tables.

- [ ] **PHP service**
  - Implement the PHP service as a client of documented Django HTTP APIs.
  - Validate input and handle Django API errors.
  - Do not duplicate Django business logic.

- [ ] **RabbitMQ integration**
  - Define event contracts in `docs/events.md`.
  - Implement reliable Django publishers and Go consumers.
  - Cover retries, acknowledgements, and idempotent processing as required by the contract.

- [ ] **Testing and security**
  - Add backend, frontend, Go, and PHP tests for implemented behavior.
  - Verify authentication, authorization, input validation, and secret handling.
  - Add CI checks when the application services exist.
  - Document the test approach in `docs/testing.md` and security expectations in `docs/security.md`.

- [ ] **Final documentation and delivery preparation**
  - Update `README.md` and the documents listed in `AGENTS.md`.
  - Confirm API and event contracts match the implemented services.
  - Prepare the repository for review and delivery.

## 6. Development Workflow

Development should proceed incrementally, one task at a time.

1. Inspect the current repository, including relevant code and documentation.
2. Make a small implementation plan that identifies affected services, files, security risks, compatibility risks, and required tests.
3. Ask for approval when required by `AGENTS.md`, including multi-service changes and other decisions reserved for the project owner.
4. Implement one task at a time. Do not combine unrelated features.
5. Run the relevant tests and lint or formatting checks. Do not claim that tests passed unless they were actually executed.
6. Review the resulting changes.
7. Commit completed work only when asked, using a feature branch and a descriptive commit message.
8. Update this roadmap when a milestone is completed.

Do not push or merge without explicit approval. The human project owner makes the final architectural and Git decisions.
