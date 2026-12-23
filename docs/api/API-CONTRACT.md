# REST API Contract

This document is the official initial REST API contract for the Cloud Management Platform. It records approved design decisions. It is documentation only. Django endpoints, React clients, PHP clients, and Go service code have not been implemented yet.

OpenAPI is not part of this document. `docs/api/openapi.yaml` remains a later deliverable.

## 1. Purpose and architecture boundaries

The API manages panel authentication and the two core business entities:

- **Customer:** first name, last name, email, phone number, and registration date.
- **Service:** name, service type, status (`active` or `suspended`), customer, and creation date.

A customer can have multiple services. Customers do not authenticate in the initial version.

### Ownership and communication

- Django owns Customer and Service business logic, authorization, and PostgreSQL data.
- PostgreSQL is the source of truth.
- Redis is used only for caching and temporary data. It is not the primary database.
- RabbitMQ is used for asynchronous events. It is not a replacement for these synchronous REST APIs.
- React consumes these Django REST APIs.
- PHP consumes these Django HTTP APIs and must not duplicate Django business logic. The PHP service public endpoints are documented in `docs/api/PHP-SERVICE.md`.
- Go must not access Django-owned tables directly. Protected business operations for Go, if later required, must use documented Django APIs.
- Independent JWT verification in Go or PHP is not part of the initial implementation unless later approved.

Event payloads and queue behavior, when defined, belong in `docs/events.md`. The database schema belongs in `docs/database.md`.

User-management APIs, service-type management APIs, and service deletion are out of scope for this initial contract.

## 2. API base URL, versioning, content types, and conventions

### Base URL and versioning

All endpoints in this contract are versioned under `/api/v1/`.

Local development example:

```text
http://localhost:8000/api/v1/
```

Trailing slashes are required, following Django conventions.

### Content types

- Request bodies use `Content-Type: application/json`.
- Successful JSON responses use `Content-Type: application/json`.
- `204 No Content` responses have an empty body.
- Clients should send `Accept: application/json`.

### Common conventions

- Dates use `YYYY-MM-DD`.
- Timestamps use ISO 8601 UTC, for example `2026-12-23T11:47:00Z`.
- IDs are integers.
- Application roles are `admin`, `manager`, and `viewer`.
- `is_staff` and `is_superuser` are Django flags. They are not application roles and are not returned by these APIs.
- An application Admin is not automatically a Django superuser.
- Protected business endpoints require `Authorization: Bearer <access_token>`.
- API responses currently omit `created_at` and `updated_at`. Those columns remain in PostgreSQL.

### Approved decisions versus deferred implementation details

Approved contract decisions are binding for later implementation and consumers.

Implementation details that remain deferred are listed in section 16. They must not be treated as already chosen libraries, schema names, or extra endpoints.

## 3. Authentication

Django owns authentication and token issuance. PHP and React must use the documented login, refresh, logout, and current-user endpoints. Customers never receive these tokens in the initial version.

Access token lifetime is 15 minutes. Refresh token lifetime is 7 days. These match the current example configuration values in `.env.example`. JWT signing and verification must be configured explicitly on Django. Signing keys stay in environment variables and never in React `VITE_` values.

For the initial implementation, already-issued access tokens remain valid until their 15-minute expiration after a refresh-token family is revoked. Family revocation prevents further refreshes for that family. It does not immediately revoke existing access tokens.

### Token handling

| Token | React browser client | PHP client |
|---|---|---|
| Access token | Returned in JSON. Sent as `Authorization: Bearer <access_token>`. Keep it in memory, not in `localStorage`. | Returned in JSON. Sent as `Authorization: Bearer <access_token>`. |
| Refresh token | Set as an `HttpOnly` cookie. Not returned in JSON. Not readable by JavaScript. | Returned in JSON. Sent back in the JSON body. Not stored in a browser cookie. |

### `X-Token-Delivery` requirements

`X-Token-Delivery` selects the refresh-token response and request format. It is **not** an authentication mechanism and **not** an authorization mechanism.

Required values:

- React must send `X-Token-Delivery: cookie`.
- PHP must send `X-Token-Delivery: body`.

Rules:

- The backend must not infer the mode from `Origin`, `Referer`, or the presence of a cookie.
- If the header is omitted, return `400` with `validation_error`.
- If the header is any value other than `cookie` or `body`, return `400` with `validation_error`.
- A valid header never grants access by itself. Protected business APIs still require a valid Bearer access token and the correct application role.

This header is required on:

- `POST /api/v1/auth/login/`
- `POST /api/v1/auth/refresh/`
- `POST /api/v1/auth/logout/`

Cookie mode:

- Login sets the refresh cookie and omits `refresh_token` from JSON.
- Refresh and logout read the refresh token from the cookie.
- CSRF protection applies.

Body mode:

- Login and refresh return `refresh_token` in JSON.
- Refresh and logout read `refresh_token` from JSON.
- Cookies are not used.

### React cookie mode

Cookie settings for the refresh token:

| Setting | Value |
|---|---|
| Name | `refresh_token` |
| `HttpOnly` | Always required |
| `SameSite` | `Lax` |
| `Path` | `/api/v1/auth/` |
| `Secure` | Always required in production |
| Lifetime | 7 days |

`SameSite=Lax` is additional protection. It does not replace CSRF checks.

Local HTTP development may set `Secure=false` only through an explicit development-only setting. That setting must default to off and may be used only when the application is served over local HTTP. Production configuration must refuse to start, or otherwise reject, cookie settings that disable `Secure`. Production must also reject debug-style insecure cookie behavior.

Cookie-mode responses must never include `refresh_token` in JSON. Browser JavaScript must never receive the refresh token.

### PHP body-token mode

PHP authenticates with username and password through `POST /api/v1/auth/login/`, stores the returned refresh token as a server-side secret, and sends it back in the JSON body on refresh and logout. PHP does not depend on browser cookies.

PHP must use TLS outside local development. PHP must not verify JWTs independently in the initial implementation.

### CSRF protection

Business APIs use the Bearer access token. They are not cookie-authenticated and do not require CSRF tokens.

Cookie-mode `POST /api/v1/auth/refresh/` and `POST /api/v1/auth/logout/` are cookie-authenticated state-changing requests. They require CSRF protection:

1. Django issues a CSRF cookie that React can read.
2. React sends `X-CSRFToken` on refresh and logout.
3. Django rejects the request with `403` if the CSRF token is missing or invalid.
4. CORS allows credentials only for trusted frontend origins. Unrestricted origins must not be combined with credentials.
5. CORS must explicitly allow the `X-Token-Delivery` and `X-CSRFToken` request headers.

PHP body mode does not send the refresh cookie, so CSRF does not apply to those requests.

Login is unauthenticated. CSRF protection on cookie-mode login is recommended to reduce login CSRF. The exact CSRF cookie issuance mechanism is a deferred implementation detail.

### Refresh token rotation

Every successful refresh:

1. Validates the presented refresh token against Django-persisted token-family state.
2. Issues a new access token.
3. Issues a new refresh token in the same token family.
4. Revokes the presented refresh token.

`POST /api/v1/auth/refresh/` requires a valid, unexpired refresh token belonging to an active panel user. It does not require an existing access token and does not check an application role. `X-Token-Delivery` only selects the token delivery mode. It is not authentication.

Expired, malformed, unknown, or inactive-user refresh tokens return `401` with `authentication_failed`. Access tokens are not issued from reuse of an old refresh token.

Refresh-token reuse detection is distinct from logout:

- On `POST /api/v1/auth/refresh/`, presentation of a revoked refresh token is treated as reuse. Django revokes that token family and returns `401`.
- On `POST /api/v1/auth/logout/`, presentation of a revoked refresh token that belongs to the authenticated user is an intentional logout. Django revokes that token family, including any current replacement token, and returns `204`. Logout does not use the refresh-endpoint reuse response.

### Refresh concurrency

Refresh rotation and reuse handling must run in a database transaction and must lock the relevant refresh-token and token-family records, for example with `SELECT ... FOR UPDATE`.

Two concurrent refresh requests must not both successfully rotate the same token.

Expected outcome when the same currently valid refresh token is submitted concurrently:

1. One request acquires the lock, rotates the token, and returns `200` with a new access token and a new refresh token.
2. The other request waits for the lock. After the first request commits, the submitted token is already revoked.
3. The second request is then treated as refresh-token reuse: Django revokes that token family and returns `401`.
4. The family revocation also invalidates the replacement refresh token issued to the first request. Further refreshes for that family fail. Already-issued access tokens remain valid until their 15-minute expiration.

### Client-side refresh concurrency

React and PHP clients must use a single-flight refresh mechanism.

- If a refresh request is already in progress, other requests that need a refresh must wait for that result rather than sending another refresh request with the same token.
- Clients must not concurrently submit the same refresh token.
- Concurrent reuse detection remains a security measure. It is not a normal client retry mechanism.
- The approved server behavior is unchanged: one concurrent refresh succeeds; a second use of the same rotated token is treated as reuse; the token family is revoked and the second request receives `401`.

### Token-family storage and reuse detection

A simple blacklist is not sufficient for reuse detection.

Why:

- After rotation, the old refresh token is no longer the current token.
- If the server only remembers the latest valid token, reuse of the old token looks like an ordinary invalid token. The server cannot tell a stale client from token theft.
- If the server blacklists the old token but does not know which login session it belonged to, it cannot revoke the rest of that session safely.
- Revoking every session for the user would log out unrelated devices.

Required approach: **token family**, also called a session family.

- Each successful login creates a new token family.
- The first refresh token from that login belongs to that family.
- Each refresh rotation issues a new refresh token in the same family and revokes the previous token.
- Access tokens remain short-lived and are not the reuse-detection record.
- If a revoked refresh token from a family is presented again to `POST /api/v1/auth/refresh/`, revoke that family only and return `401`.
- Other families for the same user stay valid. A second browser or the PHP client is not logged out.
- After family revocation, refresh attempts for that family return `401`.
- Logout that presents a revoked token belonging to the authenticated user also revokes that family, but returns `204` rather than treating the request as refresh-token reuse.

Django must persist refresh-token state. Do not assume the JWT library supports this automatically.

Minimum stored fields:

- token identifier (`jti` or equivalent)
- user ID
- family ID
- issued-at and expires-at
- revoked flag and revoked-at
- replaced-by token identifier, if rotated

The refresh JWT must carry enough identity to find that stored record, at least `jti` and family ID, or the server must look up the presented token in storage.

Rotation and reuse handling must run in a database transaction and must lock the relevant refresh-token and token-family records, for example with `SELECT ... FOR UPDATE`, so two concurrent refreshes cannot both succeed with the same token.

These tables are Django authentication tables. `docs/database.md` already allows Django to own authentication-related tables. Their exact names are not defined in this contract.

Refresh-family state belongs in PostgreSQL through Django. Redis is not the source of truth for token families.

### Logout

Logout requires a valid access token.

- Cookie mode also requires the refresh cookie and a valid CSRF token. On success, Django clears the refresh cookie.
- Body mode requires `refresh_token` in JSON.

Before revoking a token family, verify that the presented refresh token belongs to the authenticated user. Logout then revokes the current token family only. Unrelated sessions for the same user remain valid.

If refresh token `R1` was rotated to `R2`, `R1` is revoked but its token family is still active. If the authenticated user logs out using `R1`, Django must revoke the entire token family, including `R2`, and return `204`. Returning `204` while leaving the family active is not allowed.

If a known refresh token belongs to another user, return `401`. Do not revoke that user's family.

If the access token is valid and the presented refresh token is already revoked, belongs to the authenticated user, and its family is already revoked, return `204`. Logout is idempotent.

Logout is distinct from refresh-token reuse detection. Logout with a revoked token belonging to the authenticated user revokes the family and returns `204`. Refresh with a revoked token revokes the family and returns `401`.

### Login

#### `POST /api/v1/auth/login/`

**Purpose:** Authenticate a panel user and issue tokens.

- **Authentication:** None
- **Roles:** None
- **Path parameters:** None
- **Query parameters:** None
- **Required header:** `X-Token-Delivery: cookie` or `X-Token-Delivery: body`

**Request JSON**

```json
{
  "username": "manager.one",
  "password": "example-password"
}
```

**React success:** `200 OK`

Headers include `Set-Cookie: refresh_token=<jwt-refresh-token>; HttpOnly; Secure; SameSite=Lax; Path=/api/v1/auth/`

```json
{
  "access_token": "<jwt-access-token>",
  "token_type": "Bearer",
  "expires_in": 900,
  "user": {
    "id": 12,
    "username": "manager.one",
    "email": "manager.one@example.com",
    "first_name": "Mina",
    "last_name": "Rahimi",
    "role": "manager"
  }
}
```

**PHP success:** `200 OK` with the same body plus `"refresh_token": "<jwt-refresh-token>"`. No refresh cookie is set.

**Errors:** `400`, `401`, `403` for CSRF failure if cookie-mode login CSRF is enforced, `429` if login throttling is implemented.

**Validation:**

- `username` and `password` are required non-empty strings.
- Invalid credentials return `401` with a generic message.
- Inactive users cannot log in.
- Password hashes are never returned.
- Missing or unsupported `X-Token-Delivery` returns `400`.

### Refresh

#### `POST /api/v1/auth/refresh/`

**Purpose:** Rotate the refresh token and issue a new access token.

- **Authentication:** A valid, unexpired refresh token belonging to an active panel user, supplied by cookie or body according to `X-Token-Delivery`
- **Roles:** None. Refresh does not require an existing access token or a separate application role. `X-Token-Delivery` is not authentication.
- **Path parameters:** None
- **Query parameters:** None

**React request**

- Header: `X-Token-Delivery: cookie`
- Header: `X-CSRFToken: <csrf-token>`
- Cookie: `refresh_token=<jwt-refresh-token>`
- Body: empty JSON `{}`

**PHP request**

- Header: `X-Token-Delivery: body`

```json
{
  "refresh_token": "<jwt-refresh-token>"
}
```

**React success:** `200 OK`

A new refresh cookie is set. The previous refresh token is revoked.

```json
{
  "access_token": "<new-jwt-access-token>",
  "token_type": "Bearer",
  "expires_in": 900
}
```

**PHP success:** `200 OK`

```json
{
  "access_token": "<new-jwt-access-token>",
  "refresh_token": "<new-jwt-refresh-token>",
  "token_type": "Bearer",
  "expires_in": 900
}
```

**Errors:** `400`, `401`, `403`

**Validation:**

- `X-Token-Delivery` is required, but it only selects the token delivery mode.
- Cookie mode requires the refresh cookie. If the refresh cookie is missing, return `401` with `authentication_failed` and the standard error envelope.
- Body mode requires `refresh_token`. If `refresh_token` is missing from the request body, return `400` with `validation_error` and the standard error envelope.
- CSRF is required in cookie mode.
- The refresh token must be valid, unexpired, and belong to an active panel user.
- An existing access token is not required.
- Expired, malformed, unknown, or inactive-user refresh tokens return `401`.
- Reuse of a revoked refresh token revokes that token family and returns `401`.

### Logout endpoint

#### `POST /api/v1/auth/logout/`

**Purpose:** Revoke the current refresh-token family and clear the refresh cookie when cookie mode is used.

- **Authentication:** Access token required, plus refresh cookie or body refresh token
- **Roles:** Admin, Manager, Viewer
- **Path parameters:** None
- **Query parameters:** None

**React request**

- Header: `Authorization: Bearer <access_token>`
- Header: `X-Token-Delivery: cookie`
- Header: `X-CSRFToken: <csrf-token>`
- Cookie: `refresh_token=<jwt-refresh-token>`

**PHP request**

- Header: `Authorization: Bearer <access_token>`
- Header: `X-Token-Delivery: body`

```json
{
  "refresh_token": "<jwt-refresh-token>"
}
```

**Success:** `204 No Content`

Cookie mode also clears the refresh cookie.

**Errors:** `400`, `401`, `403`

**Validation:** Before revoking a token family, verify that the presented refresh token belongs to the authenticated user. A known token belonging to another user returns `401` and must not revoke that user's family.

**Idempotency:** If `R1` was rotated to `R2` and the authenticated user logs out using revoked `R1`, revoke the entire token family, including `R2`, and return `204`. If the family is already revoked, return `204` when the access token is valid and the presented token belongs to the authenticated user.

### Current user

#### `GET /api/v1/auth/me/`

**Purpose:** Return the authenticated panel user.

- **Authentication:** Access token
- **Roles:** Admin, Manager, Viewer
- **Path parameters:** None
- **Query parameters:** None
- **Request body:** None

**Success:** `200 OK`

```json
{
  "id": 12,
  "username": "manager.one",
  "email": "manager.one@example.com",
  "first_name": "Mina",
  "last_name": "Rahimi",
  "role": "manager"
}
```

**Errors:** `401`

Do not return `password`, refresh tokens, `is_staff`, or `is_superuser`.

## 4. Application roles and authorization matrix

These role rules are initial product assumptions for the first implementation.

- **Admin:** all permissions for the APIs included in this initial scope. User-management APIs are out of scope.
- **Manager:** manage all customers and services, including status changes and allowed customer deletion.
- **Viewer:** read-only access.
- Customers do not sign in.
- All authenticated panel users currently operate against the full customer and service directory, according to role.
- There is no customer-specific assignment model in the initial version.

Authorization is enforced by Django. React may hide controls for usability, but that is not authorization.

| Action | Unauthenticated | Viewer | Manager | Admin |
|---|---|---|---|---|
| Login | Yes | Yes | Yes | Yes |
| Refresh | Valid refresh token for an active panel user | Valid refresh token for an active panel user | Valid refresh token for an active panel user | Valid refresh token for an active panel user |
| Logout / current user | No | Yes | Yes | Yes |
| List or retrieve customers and services | No | Yes | Yes | Yes |
| View status history and service types | No | Yes | Yes | Yes |
| Create or update customers | No | No | Yes | Yes |
| Delete a customer with no services | No | No | Yes | Yes |
| Create services | No | No | Yes | Yes |
| Change service status | No | No | Yes | Yes |

Unauthenticated requests to protected endpoints return `401` with `WWW-Authenticate`. Authenticated users without permission return `403`. The JWT authentication class must be configured so Django REST Framework can return `401` with a `WWW-Authenticate` header.

## 5. Complete endpoint summary

| Method | URL | Purpose | Auth | Roles |
|---|---|---|---|---|
| `POST` | `/api/v1/auth/login/` | Issue access token; set refresh cookie or return refresh token by client mode | Public, plus `X-Token-Delivery` | None |
| `POST` | `/api/v1/auth/refresh/` | Rotate refresh token and issue a new access token | Valid refresh cookie or body token for an active panel user | None |
| `POST` | `/api/v1/auth/logout/` | Revoke the current refresh-token family and clear the cookie when used | Access token plus refresh cookie or body token | Admin, Manager, Viewer |
| `GET` | `/api/v1/auth/me/` | Return the current panel user | Access token | Admin, Manager, Viewer |
| `GET` | `/api/v1/customers/` | List customers | Access token | Admin, Manager, Viewer |
| `POST` | `/api/v1/customers/` | Create a customer | Access token | Admin, Manager |
| `GET` | `/api/v1/customers/{customer_id}/` | Retrieve customer details | Access token | Admin, Manager, Viewer |
| `PATCH` | `/api/v1/customers/{customer_id}/` | Update a customer | Access token | Admin, Manager |
| `DELETE` | `/api/v1/customers/{customer_id}/` | Delete a customer with no services | Access token | Admin, Manager |
| `GET` | `/api/v1/customers/{customer_id}/services/` | List services for one customer | Access token | Admin, Manager, Viewer |
| `GET` | `/api/v1/service-types/` | List service types | Access token | Admin, Manager, Viewer |
| `GET` | `/api/v1/services/` | List services | Access token | Admin, Manager, Viewer |
| `POST` | `/api/v1/services/` | Create a service and initial status history | Access token | Admin, Manager |
| `GET` | `/api/v1/services/{service_id}/` | Retrieve service details | Access token | Admin, Manager, Viewer |
| `POST` | `/api/v1/services/{service_id}/status/` | Change status under a row lock and write history | Access token | Admin, Manager |
| `GET` | `/api/v1/services/{service_id}/status-history/` | List status history | Access token | Admin, Manager, Viewer |

`GET /api/v1/service-types/` is a supporting endpoint. Service creation needs a valid active `service_type_id` from the lookup table in `docs/database.md`.

Status changes are not performed through generic customer or service `PATCH`. Service `PATCH`, service `DELETE`, service-type write APIs, and user-management APIs are not part of this contract.

## 6. Detailed request and response contracts

Authentication contracts are defined in section 3. This section documents the remaining business endpoints.

JSON examples use placeholder tokens and example data only. They do not contain real credentials or secrets.

### Customer object

```json
{
  "id": 101,
  "first_name": "Sara",
  "last_name": "Nouri",
  "email": "sara.nouri@example.com",
  "phone_number": "+989120000000",
  "registration_date": "2026-01-15"
}
```

### Service object

```json
{
  "id": 501,
  "name": "sara-vps-01",
  "status": "active",
  "creation_date": "2026-02-01",
  "customer": {
    "id": 101,
    "first_name": "Sara",
    "last_name": "Nouri"
  },
  "service_type": {
    "id": 1,
    "code": "vps",
    "name": "VPS"
  }
}
```

### `GET /api/v1/customers/`

**Purpose:** List customers.

- **Authentication:** Access token
- **Roles:** Admin, Manager, Viewer
- **Path parameters:** None

**Success:** `200 OK`

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 101,
      "first_name": "Sara",
      "last_name": "Nouri",
      "email": "sara.nouri@example.com",
      "phone_number": "+989120000000",
      "registration_date": "2026-01-15"
    }
  ]
}
```

**Errors:** `400` for invalid `page_size` or query values, `401`, `403`, `404` for an invalid or out-of-range page number.

### `POST /api/v1/customers/`

**Purpose:** Create a customer.

- **Authentication:** Access token
- **Roles:** Admin, Manager
- **Path parameters:** None
- **Query parameters:** None

**Request JSON**

```json
{
  "first_name": "Sara",
  "last_name": "Nouri",
  "email": "sara.nouri@example.com",
  "phone_number": "+989120000000",
  "registration_date": "2026-01-15"
}
```

**Success:** `201 Created` with the customer object, including `id`.

**Errors:** `400`, `401`, `403`, `409`

### `GET /api/v1/customers/{customer_id}/`

**Purpose:** Retrieve one customer.

- **Authentication:** Access token
- **Roles:** Admin, Manager, Viewer
- **Query parameters:** None
- **Request body:** None

**Success:** `200 OK` with the customer object.

**Errors:** `401`, `403`, `404`

This response does not embed the customer's services. Those are listed by `GET /api/v1/customers/{customer_id}/services/`.

### `PATCH /api/v1/customers/{customer_id}/`

**Purpose:** Partially update a customer.

- **Authentication:** Access token
- **Roles:** Admin, Manager
- **Query parameters:** None

**Request JSON**

```json
{
  "phone_number": "+989121111111"
}
```

**Success:** `200 OK` with the updated customer object.

**Errors:** `400`, `401`, `403`, `404`, `409`

**Idempotency:** Repeating the same `PATCH` with the same values is effectively idempotent.

### `DELETE /api/v1/customers/{customer_id}/`

**Purpose:** Delete a customer only when the approved deletion policy allows it.

- **Authentication:** Access token
- **Roles:** Admin, Manager
- **Query parameters:** None
- **Request body:** None

**Success:** `204 No Content`

**Errors:** `401`, `403`, `404`, `409`

### `GET /api/v1/customers/{customer_id}/services/`

**Purpose:** List services belonging to one customer.

- **Authentication:** Access token
- **Roles:** Admin, Manager, Viewer

**Query parameters:** `page`, `page_size`, `status`, `service_type_id`, `search`, `ordering`

Service search matches service `name` only. Allowed `ordering` values are `id`, `-id`, `name`, and `-name`. Default ordering is `-id`. Unknown ordering fields return `400`.

**Success:** `200 OK` with a paginated service list.

**Errors:** `400` for invalid `page_size` or query values, `401`, `403`, `404` if the customer does not exist or the page number is invalid or out of range.

If the customer does not exist, return `404`. Do not return another customer's services.

### `GET /api/v1/service-types/`

**Purpose:** List service types that can be assigned to a service.

- **Authentication:** Access token
- **Roles:** Admin, Manager, Viewer
- **Path parameters:** None

**Success:** `200 OK`

```json
{
  "count": 2,
  "next": null,
  "previous": null,
  "results": [
    { "id": 1, "code": "vps", "name": "VPS", "is_active": true },
    { "id": 2, "code": "cloud_server", "name": "Cloud Server", "is_active": true }
  ]
}
```

**Errors:** `400` for invalid `page_size` or query values, `401`, `403`, `404` for an invalid or out-of-range page number.

### `GET /api/v1/services/`

**Purpose:** List services.

- **Authentication:** Access token
- **Roles:** Admin, Manager, Viewer
- **Path parameters:** None

**Query parameters:** `page`, `page_size`, `customer_id`, `status`, `service_type_id`, `search`, `ordering`

Service search matches service `name` only. Allowed `ordering` values are `id`, `-id`, `name`, and `-name`. Default ordering is `-id`. Unknown ordering fields return `400`.

**Success:** `200 OK`

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 501,
      "name": "sara-vps-01",
      "status": "active",
      "creation_date": "2026-02-01",
      "customer": {
        "id": 101,
        "first_name": "Sara",
        "last_name": "Nouri"
      },
      "service_type": {
        "id": 1,
        "code": "vps",
        "name": "VPS"
      }
    }
  ]
}
```

**Errors:** `400` for invalid `page_size` or query values, `401`, `403`, `404` for an invalid or out-of-range page number.

List and detail queries must avoid N+1 loading of customer and service type.

### `POST /api/v1/services/`

**Purpose:** Create a service for one existing customer and record the initial status-history row.

- **Authentication:** Access token
- **Roles:** Admin, Manager
- **Path parameters:** None
- **Query parameters:** None

**Request JSON**

```json
{
  "name": "sara-vps-01",
  "customer_id": 101,
  "service_type_id": 1,
  "status": "active",
  "creation_date": "2026-02-01"
}
```

**Success:** `201 Created` with the service object.

**Errors:** `400`, `401`, `403`, `404`

**Validation:** A nonexistent `customer_id` or `service_type_id` returns `404`. If the referenced service type exists but is inactive, return `400` with `validation_error`.

Initial history behavior is defined in section 12.

### `GET /api/v1/services/{service_id}/`

**Purpose:** Retrieve one service.

- **Authentication:** Access token
- **Roles:** Admin, Manager, Viewer
- **Query parameters:** None
- **Request body:** None

**Success:** `200 OK` with the service object.

**Errors:** `401`, `403`, `404`

### `POST /api/v1/services/{service_id}/status/`

**Purpose:** Change service status between `active` and `suspended` and record history.

- **Authentication:** Access token
- **Roles:** Admin, Manager
- **Query parameters:** None

**Request JSON**

```json
{
  "status": "suspended",
  "reason": "Non-payment"
}
```

**Success:** `200 OK`

```json
{
  "id": 501,
  "name": "sara-vps-01",
  "status": "suspended",
  "creation_date": "2026-02-01",
  "customer": {
    "id": 101,
    "first_name": "Sara",
    "last_name": "Nouri"
  },
  "service_type": {
    "id": 1,
    "code": "vps",
    "name": "VPS"
  }
}
```

**Validation:** `status` is required and must be `active` or `suspended`. `reason` is optional and must be at most 500 characters.

**Errors:** `400`, `401`, `403`, `404`

Concurrency, history, and idempotent repeated status requests are defined in section 13.

### `GET /api/v1/services/{service_id}/status-history/`

**Purpose:** Retrieve status history for one service.

- **Authentication:** Access token
- **Roles:** Admin, Manager, Viewer

**Success:** `200 OK`

```json
{
  "count": 2,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 9002,
      "old_status": "active",
      "new_status": "suspended",
      "changed_at": "2026-03-10T08:15:00Z",
      "reason": "Non-payment",
      "changed_by": {
        "id": 12,
        "username": "manager.one",
        "role": "manager"
      }
    },
    {
      "id": 9001,
      "old_status": null,
      "new_status": "active",
      "changed_at": "2026-02-01T10:00:00Z",
      "reason": null,
      "changed_by": {
        "id": 12,
        "username": "manager.one",
        "role": "manager"
      }
    }
  ]
}
```

**Errors:** `400` for invalid `page_size`, `401`, `403`, `404` if the service does not exist or the page number is invalid or out of range.

Default ordering is newest first. If `changed_by` later becomes null after a user deletion, return `"changed_by": null`.

### Example requests

Login from React:

```http
POST /api/v1/auth/login/ HTTP/1.1
Content-Type: application/json
X-Token-Delivery: cookie

{
  "username": "viewer.one",
  "password": "example-password"
}
```

Create customer:

```http
POST /api/v1/customers/ HTTP/1.1
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "first_name": "Sara",
  "last_name": "Nouri",
  "email": "Sara.Nouri@Example.com",
  "phone_number": "+989120000000",
  "registration_date": "2026-01-15"
}
```

Uniqueness is case-insensitive, so `Sara.Nouri@example.com` conflicts with `sara.nouri@example.com`. The stored and returned email should be normalized consistently.

Forbidden write by Viewer:

```http
POST /api/v1/customers/ HTTP/1.1
Authorization: Bearer <viewer_access_token>
Content-Type: application/json

{
  "first_name": "Sara",
  "last_name": "Nouri",
  "email": "sara.nouri@example.com",
  "phone_number": "+989120000000",
  "registration_date": "2026-01-15"
}
```

```http
HTTP/1.1 403 Forbidden
```

```json
{
  "error": {
    "code": "permission_denied",
    "message": "You do not have permission to perform this action.",
    "details": {}
  }
}
```

Delete customer with services:

```http
HTTP/1.1 409 Conflict
```

```json
{
  "error": {
    "code": "customer_has_services",
    "message": "Customer cannot be deleted while services still exist.",
    "details": {
      "customer_id": 101
    }
  }
}
```

## 7. Path and query parameters

### Path parameters

| Parameter | Endpoints | Type | Rules |
|---|---|---|---|
| `customer_id` | Customer detail, update, delete, and nested service list | integer | Must identify an existing customer |
| `service_id` | Service detail, status update, and status history | integer | Must identify an existing service |

### Query parameters

| Parameter | Endpoints | Type | Default | Rules |
|---|---|---|---|---|
| `page` | All list endpoints | integer | `1` | Invalid or out-of-range page numbers return `404` with `not_found` |
| `page_size` | All list endpoints | integer | `20` | Maximum `50`. Invalid `page_size` values, including values above `50`, return `400` with `validation_error` |
| `search` | Customer list; service lists | string | omitted | Customer search matches first name, last name, or email. Service search matches service `name` only |
| `email` | Customer list | string | omitted | Exact case-insensitive match |
| `ordering` | Customer list; service lists | string | endpoint default | Leading `-` means descending. Customer lists allow only `last_name`, `-last_name`, `registration_date`, `-registration_date`, `id`, and `-id`. `first_name` is not a public ordering parameter. Service lists allow only `id`, `-id`, `name`, and `-name`. Unknown fields return `400` |
| `status` | Service lists | string | omitted | `active` or `suspended` |
| `service_type_id` | Service lists | integer | omitted | Exact match |
| `customer_id` | `GET /api/v1/services/` | integer | omitted | Exact match |
| `is_active` | Service-type list | boolean | `true` | Filter active or retired types |

List endpoints:

- `GET /api/v1/customers/`
- `GET /api/v1/customers/{customer_id}/services/`
- `GET /api/v1/service-types/`
- `GET /api/v1/services/`
- `GET /api/v1/services/{service_id}/status-history/`

Status history accepts `page` and `page_size` only.

The nested customer service list does not take `customer_id` as a query parameter. The customer is identified by the path.

## 8. Validation rules

All external input is validated by Django. Frontend checks are for usability only.

### Authentication

- Login requires non-empty `username` and `password`.
- Login uses `username`, matching Django `AbstractUser`.
- `X-Token-Delivery` is required on login, refresh, and logout.
- Cookie-mode refresh and logout require a valid CSRF token.
- Body-mode refresh and logout require `refresh_token`.
- Refresh requires a valid, unexpired refresh token belonging to an active panel user. It does not require an access token or an application role.
- Cookie-mode refresh with a missing refresh cookie returns `401` with `authentication_failed`.
- Body-mode refresh with a missing `refresh_token` returns `400` with `validation_error`.
- Before revoking a token family on logout, verify that the presented refresh token belongs to the authenticated user.
- A known logout refresh token belonging to another user returns `401` and must not revoke that user's family.
- Logout with a revoked refresh token belonging to the authenticated user revokes that token family, including any current replacement token, and returns `204`.
- Refresh with a revoked refresh token revokes that token family and returns `401`.

### Customers

- Create requires `first_name`, `last_name`, `email`, `phone_number`, and `registration_date`.
- Names are required and 1–100 characters.
- Email must be a valid email address and unique case-insensitively.
- Phone number is required, maximum 32 characters, and is not unique.
- `registration_date` must be a valid date.
- `PATCH` requires at least one updatable field and applies the same field rules as create.

### Services

- `name` is required and 1–150 characters.
- `customer_id` must exist. A nonexistent `customer_id` returns `404`.
- `service_type_id` must exist and be active. A nonexistent `service_type_id` returns `404`. If the service type exists but is inactive, return `400` with `validation_error`.
- `status` must be `active` or `suspended`. If omitted on create, default to `active`.
- `creation_date` is required and must be a valid date.
- Status change requires `status` of `active` or `suspended`.
- `reason` is optional and must be at most 500 characters.

### Service types

- Only existing lookup rows are returned.
- The default list filter is active types.

### Query validation

- Reject unknown ordering fields with `400`.
- Customer lists accept only `last_name`, `-last_name`, `registration_date`, `-registration_date`, `id`, and `-id` for `ordering`.
- `first_name` is not a public customer ordering parameter. It may be used only as an internal deterministic tie-breaker in the default customer ordering.
- Service lists accept only `id`, `-id`, `name`, and `-name` for `ordering`.
- Service search matches service `name` only.
- Invalid `page_size` values, including values above 50, return `400` with `validation_error`.
- Invalid or out-of-range page numbers return `404` with `not_found`.
- Reject invalid `status` values.
- Empty lists return `200` with `"results": []`.

## 9. HTTP status codes and consistent error envelope

All errors use one JSON shape:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Request validation failed.",
    "details": {
      "email": ["Enter a valid email address."]
    }
  }
}
```

Django REST Framework's default validation body is field-keyed. The backend must translate that into this envelope so clients see one shape. Internal exception details must not be copied into `message` or `details`.

| Case | HTTP | `code` | `details` |
|---|---|---|---|
| Serializer, query, JSON, `page_size`, `X-Token-Delivery`, missing body-mode `refresh_token`, or inactive `service_type_id` validation | `400` | `validation_error` | Field names mapped to message lists, including `non_field_errors` when needed |
| Missing or invalid access token | `401` | `authentication_failed` | `{}` |
| Invalid login credentials | `401` | `authentication_failed` | `{}`; generic message |
| Missing cookie-mode refresh cookie, or invalid, expired, revoked, reused, or inactive-user refresh token | `401` | `authentication_failed` | `{}` |
| Authenticated but role not allowed | `403` | `permission_denied` | `{}` |
| CSRF failure | `403` | `csrf_failed` | `{}` |
| Unknown resource | `404` | `not_found` | `{}` |
| Invalid or out-of-range page number | `404` | `not_found` | `{}` |
| Duplicate customer email | `409` | `conflict` | `{ "email": ["A customer with this email already exists."] }` |
| Delete customer with services | `409` | `customer_has_services` | `{ "customer_id": 101 }` |
| Login throttling, if implemented | `429` | `throttled` | `{}` |
| Unexpected server error | `500` | `server_error` | `{}`; no exception text, SQL, or stack trace |

Success codes:

| HTTP | When to use |
|---|---|
| `200` | Successful read, update, refresh, login, or status change |
| `201` | Successful create |
| `204` | Successful delete or logout |

Do not return stack traces, SQL errors, password hashes, tokens in error bodies, or secret configuration.

Login failures use a generic `401` message so the API does not reveal whether a username exists. Refresh reuse also returns a generic `401` and must not expose extra theft-detection details.

## 10. Pagination, filtering, search, and ordering

List endpoints return Django REST Framework page-number pagination:

```json
{
  "count": 1023,
  "next": "https://api.example.com/api/v1/customers/?page=3",
  "previous": "https://api.example.com/api/v1/customers/?page=1",
  "results": []
}
```

Conventions:

- `page` default `1`
- `page_size` default `20`, maximum `50`
- Invalid `page_size` values, including values above `50`, return `400` with `validation_error`
- Invalid or out-of-range page numbers return `404` with `not_found`, matching Django REST Framework `PageNumberPagination`
- `search` uses DRF-style search
- `ordering` uses a leading `-` for descending order
- Filters are exact unless documented as search
- Empty lists return `200` with `"results": []`

Default ordering:

- Customers: `last_name`, `first_name`, `id`
- Services: `-id`
- Status history: `-changed_at`, `-id`

In the default customer ordering, `first_name` is only an internal deterministic tie-breaker. It is not a public ordering parameter.

Approved customer ordering values:

- `last_name`
- `-last_name`
- `registration_date`
- `-registration_date`
- `id`
- `-id`

`ordering=first_name` and `ordering=-first_name` return `400` with `validation_error`.

Customer search matches first name, last name, or email.

Service search matches service `name` only. This applies to both `GET /api/v1/services/` and `GET /api/v1/customers/{customer_id}/services/`.

Approved service ordering values for both service list endpoints:

- `id`
- `-id`
- `name`
- `-name`

Default service ordering remains `-id`. Unknown ordering fields return `400`.

Offset pagination is acceptable for the first implementation. List queries should use indexed lookup, filter, and sort paths from `docs/database.md`.

## 11. Customer deletion policy

- Endpoint: `DELETE /api/v1/customers/{customer_id}/`
- Allowed roles: Admin, Manager
- Viewer: `403`
- Allowed only when the customer has no services
- If services exist: `409 Conflict` with code `customer_has_services`
- No cascade delete
- Success: `204 No Content`
- Missing customer: `404`

This matches `docs/database.md`: deleting a customer who still has services is rejected, and cascading deletes from customers to services are not allowed.

Service deletion is not part of this API. `docs/database.md` also rejects deleting a service that has status history.

## 12. Service creation and initial status history

Creating a service and writing its initial history row must happen in one database transaction. The same atomic history rule used for later status changes applies: if either write fails, neither change is committed.

When a service is first created through the API:

- Insert one `service_status_history` row in the same transaction as the service insert.
- `old_status` = `null`
- `new_status` = the created service status
- `changed_by_id` = the authenticated user who created the service
- `changed_at` = current timestamp
- `reason` = `null`

`docs/database.md` currently marks `changed_by_id` as nullable. That nullability exists so history can survive a later user deletion (`ON DELETE SET NULL`). API writes, including initial service creation and later status changes, must populate `changed_by` with the authenticated user. Direct inserts that omit `changed_by` are invalid application behavior.

If the transaction fails, neither the service row nor the history row remains committed.

## 13. Concurrent service status updates

A database transaction alone is not enough. Two requests can both read `active`, both decide to write `suspended`, and both insert history. The result can be duplicate history rows, or history whose `old_status` does not match the actual previous value.

Required strategy: **row-level lock**.

For `POST /api/v1/services/{service_id}/status/`:

1. Start a database transaction.
2. Load the service with `SELECT ... FOR UPDATE`.
3. Read the locked row's current status. That value is the actual `old_status`.
4. If the requested status equals the current status, commit no changes and return `200` with the current service. Do not insert a history row.
5. Otherwise update `services.status` and `updated_at`.
6. Insert `service_status_history` with:
   - `old_status` = status read under the lock
   - `new_status` = requested status
   - `changed_by_id` = authenticated user
   - `changed_at` = current timestamp
   - `reason` = optional request value, at most 500 characters
7. Commit. If any step fails, roll back both the service update and the history insert.

Repeated requests that ask for the already current status are idempotent: return `200` and do not write duplicate history.

The same transaction rule applies when creating a service and writing its initial history row.

Optimistic concurrency with a version column is not required for the initial design. Pessimistic locking is sufficient and matches the current schema.

When RabbitMQ is added later, a status change may also publish an event. The database history remains the audit record. The event is a notification, not a replacement for `service_status_history` or for this REST endpoint.

## 14. Security requirements

- Validate all input in Django.
- Enforce roles on every protected endpoint.
- Use ORM queries or parameterized queries only.
- Hash passwords with Django's password hasher.
- Configure JWT signing and verification explicitly on Django. Keep signing keys in environment variables.
- Reject unsigned or invalid tokens.
- Keep access tokens short-lived.
- After refresh-token family revocation, already-issued access tokens remain valid until their 15-minute expiration. Family revocation prevents further refreshes only.
- Keep React refresh tokens in an `HttpOnly` cookie. Do not expose them to browser JavaScript.
- Require `X-Token-Delivery` and do not treat it as authentication.
- Require CSRF protection for cookie-mode refresh and logout.
- Keep `Secure` enabled for refresh cookies in production.
- Restrict CORS to trusted frontend origins. Do not use unrestricted origins with credentials.
- CORS must explicitly allow the `X-Token-Delivery` and `X-CSRFToken` request headers.
- Refresh rotation and reuse handling must use a database transaction and row-level locking of the relevant refresh-token and token-family records.
- React and PHP clients must use single-flight refresh and must not concurrently submit the same refresh token. Concurrent reuse detection is a security measure, not a normal client retry mechanism.
- Logout must revoke the token family even when the presented token was already rotated, provided the token belongs to the authenticated user.
- Do not put JWT secrets or backend credentials in React `VITE_` variables.
- Do not log passwords, tokens, or unnecessary personal data.
- Do not return password hashes, refresh tokens in cookie-mode JSON, `is_staff`, `is_superuser`, or internal exception details.
- Rate-limit login attempts if feasible in the first backend phase.
- Customer deletion remains restricted and must not cascade.
- Status changes must be atomic with history insertion and must use row locking.
- PHP and Go must call documented HTTP APIs rather than the database.
- PHP must keep body-mode refresh tokens as server-side secrets.
- Authorization is enforced by Django, not by React.

## 15. Database consistency notes and relevant references

This contract is consistent with `docs/database.md` on:

- table ownership and field names
- required customer and service fields
- nullable history `old_status`, `changed_by_id`, and `reason`
- foreign keys from services to customers and service types
- history foreign keys to services and users
- customer deletion restriction
- service status values `active` and `suspended`
- atomic status update plus history insert
- Django ownership of authentication-related tables

API field mapping:

| API field | Database field | Consistent |
|---|---|---|
| `id` | `BIGSERIAL` / integer | Yes |
| customer `email`, `phone_number`, `registration_date` | same names; email unique case-insensitively; phone not unique | Yes |
| `customer_id`, `service_type_id` | foreign keys | Yes |
| `status` | `active` / `suspended` | Yes |
| history `old_status`, `new_status`, `changed_by`, `changed_at`, `reason` | matching columns | Yes |
| customer delete | reject if services exist | Yes |
| service delete API | not offered | Yes |

Relevant references:

- `AGENTS.md`
- `docs/database.md`
- `.cursor/rules/backend.mdc`
- `.cursor/rules/frontend.mdc`
- `.cursor/rules/php-service.mdc`
- `.cursor/rules/go-service.mdc`
- `.cursor/rules/security.mdc`
- `.env.example` for current example token lifetimes and local base URLs

`docs/database.md` was not modified by this contract. A later documentation update should clarify that `service_status_history.changed_by_id` is nullable only after a later user deletion, while API writes must set the authenticated user.

## 16. Open implementation decisions that are intentionally deferred

These items are not approved extra features. They remain open until a later explicit decision.

1. JWT library choice. The contract requires Django-issued JWTs and persisted token-family state, not a specific package.
2. Exact Django table names and migrations for refresh-token families.
3. Exact CSRF cookie issuance mechanism and whether cookie-mode login CSRF is enforced in the first backend phase.
4. Whether login should later accept email in addition to username. The current contract uses username only.
5. Whether customer deletion should later be limited to Admin. The current contract allows Admin and Manager.
6. Whether service create should later accept an optional `reason` for the initial history row. The current contract records `reason` as `null`.
7. Whether API responses should later include `created_at` and `updated_at`.
8. Default ordering for `GET /api/v1/service-types/` beyond stable pagination.
9. Login rate-limit thresholds and storage, if throttling is implemented.
10. Email storage normalization, provided uniqueness remains case-insensitive and returned values stay consistent.
11. Later `docs/database.md` wording for `changed_by_id`.
12. Later `docs/api/openapi.yaml`.
13. RabbitMQ event names and payloads. Those belong in `docs/events.md` and are not a substitute for this REST contract.
14. Service name or type updates, service deletion, service-type management writes, and user-management APIs.

No APIs described in this document are implemented yet.
