---
name: add-api-endpoint
description: Guides the implementation or modification of REST API endpoints across the Django backend and their frontend or service consumers. Use when adding, changing, or extending an API endpoint.
---

# Add API Endpoint

Add or modify a REST API endpoint and update only the consumers that actually use it.

Project-specific constraints live in `AGENTS.md` and `.cursor/rules/`. Use those files as the source of truth instead of restating their detailed conventions.

## Architectural constraints

- Django remains the owner of Customer and Service business logic and data.
- PHP and Go communicate with Django through documented HTTP APIs.
- Do not duplicate Django business logic in other services.
- Follow the JWT and security scope defined in `AGENTS.md` and the relevant rules.
- Do not introduce new frameworks, services, or dependencies without approval.

## Workflow

Copy this checklist and follow it in order:

```text
Task Progress:
- [ ] Understand the requested endpoint and acceptance criteria
- [ ] Inspect existing API documentation and relevant code
- [ ] Identify affected components and services
- [ ] Prepare an implementation plan before coding
- [ ] Request approval before multi-service changes
- [ ] Implement Django REST Framework backend changes where appropriate
- [ ] Update frontend API integration only when required
- [ ] Update PHP or Go consumers only when they use the affected endpoint
- [ ] Handle loading, empty, validation, and error states where relevant
- [ ] Add or update tests for affected behavior
- [ ] Update README or architecture notes when the public API changes
- [ ] Review the final diff and report results
```

### 1. Understand the requested endpoint and acceptance criteria

- Confirm the HTTP method, path, purpose, request fields, response fields, and auth requirements.
- Confirm the acceptance criteria and any explicitly out-of-scope work.
- Ask questions when the contract or authorization rules are unclear. Do not invent requirements.

### 2. Inspect existing API documentation and relevant code

- Read `AGENTS.md` and `.cursor/rules/project.mdc`.
- Read the rules that match the services likely to change:
  - `.cursor/rules/backend.mdc`
  - `.cursor/rules/frontend.mdc`
  - `.cursor/rules/php-service.mdc`
  - `.cursor/rules/go-service.mdc`
  - `.cursor/rules/security.mdc`
- Inspect the current Django views, serializers, and consumer code for the existing contract.
- Inspect the relevant Django, frontend, PHP, and Go code for the current contract and consumers.
- If the existing contract is unclear, say so and include the missing documentation in the plan.

### 3. Identify affected components and services

- List Django files that must change.
- List frontend, PHP, or Go consumers that actually call the endpoint.
- Identify compatibility risks for existing clients.
- Identify security risks, especially authentication, authorization, and data exposure.

### 4. Prepare an implementation plan before coding

Explain:

1. The proposed endpoint contract.
2. Affected services and files.
3. Whether models or migrations are required.
4. Security and compatibility risks.
5. Tests to add or update.
6. Documentation to update.

### 5. Request user approval before implementing multi-service changes

- If more than one service will change, present the plan and wait for approval before coding.
- If the change is limited to Django and its documentation, still explain the plan before implementation when the contract is new or unclear.

### 6. Implement backend changes in Django REST Framework where appropriate

Change only what the approved endpoint requires:

- Models only when the data schema must change.
- Serializers and validation.
- Views and URL routing.
- Service or use-case logic.
- Permissions and authorization.
- Database migrations when required.

Keep Customer and Service business logic in Django. Follow `.cursor/rules/backend.mdc` and `.cursor/rules/security.mdc` for implementation details.

### 7. Update frontend API integration only when required

- Update React API client and UI code only if the frontend calls the affected endpoint.
- Keep HTTP calls in the existing API client layer.
- Do not move backend business rules into React.

### 8. Update PHP or Go consumers only when they actually use the affected endpoint

- Update `services/php-service/` only if the PHP service calls the endpoint.
- Update `services/go-service/` only if the Go service calls the endpoint.
- Keep those services on documented HTTP APIs. Do not let them access Django-owned tables or reimplement Django logic.

### 9. Handle loading, empty, validation, and error states where relevant

- In Django, return validated success and error responses without leaking internals.
- In React, handle loading, empty, validation, and error states for affected views.
- In PHP or Go consumers, handle timeouts, non-success responses, and invalid payloads.

### 10. Add or update tests for affected behavior

- Add or update tests for the endpoint contract, validation, permissions, and error cases.
- Add or update consumer tests only for services that changed.
- Run the relevant tests and lint checks. Never claim they passed unless they were actually executed.
- Report any tests that could not be executed.

### 11. Update documentation when the public API changes

- Update `README.md` or the relevant service README if a public endpoint changed.
- Document request, response, auth, and error behavior that consumers rely on.

### 12. Review the final diff and report results

- Review the final diff against the approved plan.
- Use `.cursor/skills/code-review/SKILL.md` if a structured review is needed.
- Summarize changed files, behavior, tests run, and remaining risks.
- Do not commit or push unless the user explicitly asks.

## Completion report

```markdown
# API Endpoint Result

## Endpoint
- Method and path:
- Purpose:

## Changed files
- ...

## Consumers updated
- Frontend:
- PHP:
- Go:

## Tests
- Executed:
- Not executed:

## Documentation
- ...

## Remaining risks
- ...
```
