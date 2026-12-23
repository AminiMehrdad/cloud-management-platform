---
name: add-rabbitmq-event
description: Guides the design, implementation, and modification of RabbitMQ event contracts, Django publishers, and Go consumers. Use when adding or changing asynchronous events.
---

# Add RabbitMQ Event

Add or change an asynchronous event contract, then update only the publishers and consumers that the contract requires.

Project-specific constraints live in `AGENTS.md` and `.cursor/rules/`. Use those files as the source of truth instead of restating their detailed conventions.

## Constraints

- `docs/events.md` is the authoritative event contract.
- Django owns Customer and Service business data.
- Go must not directly read or write Django-owned database tables.
- RabbitMQ is not the source of truth for business data.
- Do not independently change event names, payload fields, or message semantics.
- Do not introduce new infrastructure or dependencies without approval.
- Follow `AGENTS.md` and the relevant project rules.

## Workflow

Copy this checklist and follow it in order:

```text
Task Progress:
- [ ] Understand the business event and acceptance criteria
- [ ] Inspect docs/events.md and existing publishers and consumers
- [ ] Identify affected services and files
- [ ] Prepare an event implementation plan
- [ ] Request approval before contract or multi-service changes
- [ ] Define or update the event contract
- [ ] Implement the Django publisher where appropriate
- [ ] Implement or update the Go consumer where appropriate
- [ ] Consider reliability requirements
- [ ] Add or update publisher, consumer, retry, and duplicate-delivery tests
- [ ] Update docs/events.md and any relevant documentation
- [ ] Review the final diff and report results
```

### 1. Understand the business event and acceptance criteria

- Confirm the business action that produces the event and the expected consumer outcome.
- Confirm acceptance criteria and any explicitly out-of-scope work.
- Ask questions when event meaning, payload, or consumers are unclear. Do not invent requirements.

### 2. Inspect docs/events.md and existing publishers and consumers

- Read `AGENTS.md` and `.cursor/rules/project.mdc`.
- Read `.cursor/rules/backend.mdc`, `.cursor/rules/go-service.mdc`, and `.cursor/rules/security.mdc`.
- Check whether `docs/events.md` exists. Do not assume it exists.
- If `docs/events.md` is missing, say so and include creating or updating that contract file in the plan.
- Inspect existing Django publishers and Go consumers for related events, queues, and payload handling.

### 3. Identify affected services and files

- List Django publisher files that must change.
- List Go consumer files that must change.
- Identify every publisher and consumer affected by a contract change.
- Identify compatibility, reliability, and security risks.

### 4. Prepare an event implementation plan

Explain:

1. The proposed event contract.
2. Affected publishers, consumers, and files.
3. Whether an existing contract will change.
4. Reliability, security, and compatibility risks.
5. Tests to add or update.
6. Documentation to update, including `docs/events.md`.

### 5. Request approval before changing an existing event contract or making multi-service changes

- If an existing event name, payload field, or message semantic will change, present the plan and wait for approval.
- If more than one service will change, present the plan and wait for approval before coding.
- Identify all affected publishers and consumers before requesting that approval.

### 6. Define or update the event contract

Document the contract in `docs/events.md` with at least:

- Event name
- Event ID
- Timestamp
- Required payload fields
- Versioning and compatibility expectations

Do not let a publisher or consumer invent a different name, field set, or meaning.

### 7. Implement the Django publisher where appropriate

- Publish from Django only when Django owns the business change that produces the event.
- Keep Customer and Service business data in Django and PostgreSQL.
- Follow `.cursor/rules/backend.mdc` for publisher implementation details.

### 8. Implement or update the Go consumer where appropriate

- Update `services/go-service/` only when the Go service is a documented consumer of the event.
- Consume only the contract defined in `docs/events.md`.
- Do not let the Go service read or write Django-owned tables.
- Follow `.cursor/rules/go-service.mdc` for consumer implementation details.

### 9. Consider reliability

Check the plan and implementation against the documented queue behavior for:

- Durable queues
- Persistent messages
- Manual acknowledgements
- Retry behavior
- Dead-letter queues
- Idempotent processing
- Publisher confirms
- Transactional outbox when database commit and message publishing must remain consistent

Do not add new infrastructure for these items without approval. Follow the existing rules for acknowledgement, retry, and idempotency details.

### 10. Add or update tests for publishers, consumers, retries, and duplicate delivery

- Test Django publishing of the documented contract.
- Test Go consumer handling of valid events.
- Test retry behavior for transient failures.
- Test duplicate delivery and idempotent processing.
- Run the relevant tests and lint checks. Never claim they passed unless they were actually executed.
- Report any tests that could not be executed.

### 11. Update docs/events.md and any relevant documentation

- Create or update `docs/events.md` so it remains the authoritative contract.
- Update other docs only when the change affects architecture, testing, or related API behavior.
- Keep publisher and consumer code aligned with the documented contract.

### 12. Review the final diff and report results

- Review the final diff against the approved plan.
- Use `.cursor/skills/code-review/SKILL.md` if a structured review is needed.
- Summarize changed files, contract changes, tests run, and remaining risks.
- Do not commit or push unless the user explicitly asks.

## Completion report

```markdown
# RabbitMQ Event Result

## Event
- Name:
- Version:
- Publishers:
- Consumers:

## Contract changes
- ...

## Changed files
- ...

## Reliability
- ...

## Tests
- Executed:
- Not executed:

## Documentation
- docs/events.md:
- Other docs:

## Remaining risks
- ...
```
