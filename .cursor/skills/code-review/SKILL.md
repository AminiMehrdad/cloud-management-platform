---
name: code-review
description: Reviews code changes for architecture, security, correctness, tests, and documentation compliance. Use when reviewing diffs, completed tasks, or proposed changes.
---

# Code Review

Review proposed or completed changes. Do not implement fixes during the review.

Project-specific constraints live in `AGENTS.md` and `.cursor/rules/`. Use those files as the source of truth instead of restating their detailed conventions.

## Workflow

Copy this checklist and follow it in order:

```text
Review Progress:
- [ ] Inspect Git status and the current diff
- [ ] Read AGENTS.md and relevant project rules
- [ ] Check architecture and service boundaries
- [ ] Check Customer and Service data ownership
- [ ] Check authentication and authorization
- [ ] Check secrets and sensitive information
- [ ] Review validation and error handling
- [ ] Check tests and documentation
- [ ] Identify missing tests and potential regressions
- [ ] Report findings and wait for approval
```

### 1. Inspect Git status and the current diff

- Run `git status` and identify the current branch.
- Inspect staged, unstaged, and untracked changes.
- Review the full diff for the change under review, not only the latest file.
- Note files that are unrelated to the stated task.

### 2. Read AGENTS.md and relevant project rules

- Read `AGENTS.md`.
- Read `.cursor/rules/project.mdc`.
- Read each additional rule that matches the changed files:
  - `.cursor/rules/frontend.mdc`
  - `.cursor/rules/backend.mdc`
  - `.cursor/rules/go-service.mdc`
  - `.cursor/rules/php-service.mdc`
  - `.cursor/rules/security.mdc`
- Treat those files as the constraint source. Do not invent extra architecture or coding standards.

### 3. Check architecture and service boundaries

- Confirm each changed file belongs in the correct service directory.
- Confirm synchronous communication uses documented REST APIs and asynchronous communication uses RabbitMQ.
- If an API or event contract changed, check `docs/api/` or `docs/events.md` and identify affected consumers.
- Flag new services, databases, brokers, or frameworks that are not in the documented stack.

### 4. Check Customer and Service data ownership

- Confirm Django remains the owner of Customer and Service business data.
- Flag Go, PHP, or frontend code that reads or writes Django-owned tables or duplicates Django business logic.
- Confirm Redis is used only for cache or temporary data, and RabbitMQ is not treated as the source of truth.

### 5. Check authentication and authorization

- Confirm protected operations enforce authentication and authorization on the backend.
- Confirm users cannot access Customer or Service data they are not allowed to see.
- Confirm Django owns token issuance in the initial implementation.
- Flag independent JWT verification in Go or PHP unless it was explicitly approved.
- Confirm React authorization UI is treated as convenience only.

### 6. Check secrets and sensitive information

- Look for committed secrets, credentials, tokens, private keys, or `.env` files.
- Confirm configuration comes from environment variables.
- Confirm backend secrets are not present in React code or `VITE_` variables.
- Confirm logs and API responses do not expose sensitive data.

### 7. Review validation and error handling

- Confirm external input is validated at the service boundary.
- Confirm error responses are handled without leaking internals.
- Check loading, empty, timeout, and failure paths where the change affects them.
- Flag silent failures or ignored invalid input.

### 8. Check tests and documentation

- Identify tests added or updated for the change.
- Identify documentation that should have changed, including API, event, architecture, security, or testing docs when relevant.
- Never claim tests passed unless they were actually executed. If tests were not run, say so.

### 9. Identify missing tests and potential regressions

- List missing tests for changed behavior, permissions, validation, error handling, and consumers.
- Check nearby flows that share the changed state, API, event, or data.
- Flag compatibility risks for existing publishers, consumers, or clients.

### 10. Report findings and wait for approval

Do not automatically fix findings. Report the review and wait for approval before making any changes.

## Finding format

Report each finding as:

```text
- Severity: Critical | High | Medium | Low
- File: path/to/file.ext
- Location: line, symbol, or diff hunk if available
- Issue: what is wrong
- Why it matters: architecture, security, correctness, tests, or docs
- Suggested fix: what should change, without applying it
```

Severity guide:
- **Critical**: secret exposure, authorization bypass, data-ownership violation, or destructive data change
- **High**: broken contract, missing backend auth, or likely production defect
- **Medium**: missing validation, incomplete error handling, or missing required tests/docs
- **Low**: clarity, consistency, or non-blocking maintainability issues

## Review report

Use this structure:

```markdown
# Code Review Report

## Scope
- Branch:
- Files reviewed:
- Rules consulted:

## Findings
- [severity] file reference — summary

## Missing tests and regressions
- ...

## Documentation gaps
- ...

## Residual risk
- Tests not executed:
- Areas not reviewed:

## Approval
No fixes were applied. Waiting for approval before making changes.
```

If there are no findings, say so explicitly and still list missing tests, documentation gaps, and any checks that could not be completed.
