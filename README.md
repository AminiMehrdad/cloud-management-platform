# Cloud Management Platform

A monorepo for a cloud service and customer management platform.

> **Status:** Django backend APIs, the React frontend, and the Go health service are implemented for local development. Docker, PHP, and CI remain planned.

## Project Purpose

The platform is designed to manage two core business entities:

- **Customer** — customer identity and contact details (`ID`, first name, last name, email, phone number, registration date).
- **Service** — cloud services associated with a customer (`ID`, service name, service type, status: `Active` or `Suspended`, customer ID, creation date). A customer can have multiple services.

## Technology Stack

- **Frontend:** React + TypeScript
- **Backend:** Python + Django REST Framework
- **Database:** PostgreSQL
- **Cache:** Redis
- **Message Broker:** RabbitMQ
- **Additional Service (Health / Events):** Go
- **Additional Service (REST Client Module):** PHP
- **Infrastructure & Workflow:** Docker, Git

## Repository Structure

```text
cloud-management-platform/
├── frontend/                   # React + TypeScript web application
├── backend/                    # Django REST Framework core backend
├── services/
│   ├── go-service/             # Go health API and RabbitMQ consumer service
│   └── php-service/            # PHP service communicating with Django via REST APIs
├── infrastructure/
│   ├── docker/                 # Dockerfiles and container configuration (planned)
│   └── scripts/                # Operational and development helper scripts (planned)
├── docs/
│   ├── api/                    # API contracts and OpenAPI specifications (planned)
│   └── decisions/              # Architecture Decision Records (planned)
├── .cursor/
│   ├── rules/                  # Workspace editor rules
│   └── skills/                 # Reusable agent skills
├── .github/
│   └── workflows/              # CI/CD workflows (planned)
├── AGENTS.md                   # Repository architecture and engineering guidelines
├── README.md                   # Project overview
├── .env.example                # Example environment variables (placeholders only)
└── .gitignore                  # Git ignore rules
```

## High-Level Service Responsibilities

- **Django Backend (`backend/`)**: Primary backend and single source of truth for `Customer` and `Service` business logic, authentication/authorization, validation, PostgreSQL persistence, and publishing domain events to RabbitMQ.
- **React Frontend (`frontend/`)**: Web user interface consuming Django REST APIs, handling form validation, loading/error states, and authenticated user sessions.
- **Go Service (`services/go-service/`)**: Independent service exposing an HTTP health API and consuming RabbitMQ events as defined by its contract.
- **PHP Service (`services/php-service/`)**: Auxiliary service integrating with Django exclusively through documented HTTP REST APIs without duplicating Django business logic.
- **Data & Messaging Infrastructure**:
  - **PostgreSQL**: Primary persistent datastore owned by Django.
  - **Redis**: Caching and temporary data store.
  - **RabbitMQ**: Asynchronous messaging and domain event broker.

## Security Notes

- Frontend environment variables are public. Any `VITE_` value is bundled into the browser and can be read by users.
- Backend secrets must never be exposed to React, including Django secret keys, database credentials, broker passwords, and token signing keys.
- JWT signing and verification must be configured explicitly on the backend. Token lifetimes alone are not a signing configuration.
- Django remains the owner of `Customer` and `Service` business data. Other services must not independently modify Django-owned records.

## Local Frontend

The React application lives in `frontend/`. Copy public Vite settings from `frontend/.env.example` if you need a local override. `VITE_` values are public.

```bash
cd frontend
npm install
npm run dev
```

The development server runs at `http://localhost:5173` and proxies `/api` to Django at `http://localhost:8000`. Cookie-mode authentication depends on that same-origin proxy so the CSRF cookie can be read by the browser.

## Local Go Service

```bash
cd services/go-service
export GO_SERVICE_PORT=8081
export GO_SERVICE_RABBITMQ_URL='amqp://guest:guest@localhost:5672/'
go run ./cmd/server
```

Health checks are available at `http://localhost:8081/health/live/`, `http://localhost:8081/health/ready/`, and `http://localhost:8081/health/`.

## Planned Development Stages

1. **Repository & Documentation Setup** — Establish repository structure, ignore rules, environment templates, and core architecture/API documentation.
2. **Containerized Local Environment** — Add Docker Compose and service Dockerfiles for PostgreSQL, Redis, RabbitMQ, and application services.
3. **Core Django Backend** — Implement custom user authentication (JWT), role-based access control, `Customer` and `Service` models/APIs, tests, and RabbitMQ event publishing.
4. **Go & PHP Services** — Implement the Go health/event service and the PHP REST integration module with contract tests.
5. **React Frontend** — Build the TypeScript UI for authentication, customer management, and service management.
6. **CI, Testing & Hardening** — Configure automated test suites, linting, security checks, and CI workflows.
