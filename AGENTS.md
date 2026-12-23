# Cloud Management Platform — Agent Instructions

## 1. Project Overview

This repository is a cloud service and customer management platform.

Technology stack:

- Frontend: React + TypeScript
- Backend: Python + Django REST Framework
- Database: PostgreSQL
- Cache: Redis
- Message broker: RabbitMQ
- Additional service: Go
- Additional service: PHP
- Development and deployment: Docker
- Version control: Git

## 2. Core Business Domain

The system manages two primary entities:

### Customer
- ID
- First name
- Last name
- Email
- Phone number
- Registration date

### Service
- ID
- Service name
- Service type
- Status: Active or Suspended
- Customer ID
- Creation date

A customer can have multiple services.

## 3. Service Responsibilities

### Django Backend
Django REST Framework is the primary backend and owner of business logic.

It is responsible for:
- Customer management
- Service management
- Authentication and authorization
- Input validation
- Database operations
- Redis cache invalidation
- Publishing status-change events through the Outbox

### React Frontend
React is responsible for:
- User interface
- Calling backend APIs
- Displaying loading and error states
- Form validation
- Managing authenticated user sessions safely

### Go Service
Go is an independent service responsible for:
- `GET /health/`
- Optional `service_id` status as defined in `services/go-service/README.md`
- Consuming RabbitMQ `service.status_changed` events

### PHP Service
PHP is an additional service that communicates with Django through HTTP APIs.

Do not duplicate Django business logic in PHP.

## 4. Data Ownership

- PostgreSQL is the source of truth.
- Django owns Customer and Service business data.
- Redis is used for caching and temporary data, not as the primary database.
- RabbitMQ is used for asynchronous messaging, not as a replacement for PostgreSQL.
- Go and PHP must not independently modify Django-owned business tables.

## 5. Architecture Rules

- Use REST APIs for synchronous request/response communication.
- Use RabbitMQ for asynchronous status-change events.
- Keep architecture notes in `docs/architecture.md` and database notes in `docs/database.md`.
- Do not change an API contract without checking its consumers.
- Use database transactions for related database operations.

## 6. Security Rules

- Never commit secrets, passwords, API keys, or production credentials.
- Use environment variables for configuration.
- Validate all external input.
- Enforce authorization on the backend, not only in React.
- Prevent users from accessing data they are not authorized to see.
- Use secure password hashing.
- Use parameterized database queries or ORM operations.
- Do not expose sensitive information in logs or API responses.
- Do not connect development tools to production databases without explicit approval.

## 7. Development Workflow

Before implementing a task:

1. Inspect the relevant code and documentation.
2. Explain the proposed implementation.
3. Identify affected services and files.
4. Identify security and compatibility risks.
5. List the tests required.

For multi-service changes, request approval of the implementation plan before coding.

After implementation:

1. Run relevant tests.
2. Run the relevant lint and formatting checks.
3. Review the final diff.
4. Summarize changed files and behavior.
5. Report any tests that could not be executed.

## 8. Git Rules

- Use feature branches for development.
- Keep commits small and meaningful.
- Use descriptive commit messages.
- Never rewrite shared Git history without approval.
- Never commit `.env` files.
- Do not push or merge without explicit user approval.

## 9. Database Migration Rules

- Never edit a migration that has already been applied.
- Create a new migration for schema changes.
- Explain potentially destructive migrations before executing them.
- Do not drop tables or delete data without explicit approval.

## 10. Documentation

Keep these documents updated when relevant:

- `README.md`
- `docs/architecture.md`
- `docs/database.md`

## 11. Important Agent Behavior

- Do not invent requirements.
- Ask questions when an architectural decision is unclear.
- Do not introduce unnecessary dependencies.
- Prefer simple, maintainable solutions.
- Do not implement multiple unrelated features in one task.
- Never claim tests passed unless they were actually executed.
- The human project owner makes final architectural and Git decisions.
