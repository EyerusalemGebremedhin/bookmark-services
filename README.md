# Bookmark Service API

A FastAPI-based bookmark management service where each caller can save, list, retrieve, and delete their own website bookmarks. The API emphasizes strict request validation (HTTP 400 with field-level errors), caller-based ownership, and duplicate prevention using a normalized URL.

---

## 1. Overview

The Bookmark Service API is a small, self-contained REST backend built with FastAPI and SQLite. It lets a caller identified by the `X-User-Id` header save bookmarks and manage only their own collection.

The interesting part of this project is not just the happy path. It is what happens when a caller sends bad input: an empty URL, a number instead of a string, a URL longer than the limit, an unknown field, or malformed JSON. Every one of those cases returns **HTTP 400** with a structured, field-named error instead of a server error. Creating the same bookmark twice does not create a second row; it returns the existing bookmark with **HTTP 200**.

This project was built as a verified internship assignment, with automated tests covering creation, validation, retrieval, deletion, and duplicate handling.

---

## 2. Features

- Create a bookmark (`POST /bookmarks`) — `201 Created` on success, `200 OK` when the caller already has that URL.
- List the caller's own bookmarks (`GET /bookmarks`).
- Retrieve one bookmark by id (`GET /bookmarks/{bookmark_id}`).
- Delete one of the caller's bookmarks (`DELETE /bookmarks/{bookmark_id}`) — `204 No Content`.
- Strict validation: missing, empty, whitespace-only, non-string, malformed, hostless, oversized, and unknown-field inputs are all rejected with `400` and the offending field named.
- Multiple validation problems are reported together in a single response.
- Duplicate prevention keyed on the same caller + normalized URL.
- Caller isolation: accessing or deleting another user's bookmark returns `404 Not Found` (not `403`).
- A database unique constraint on `(user_id, url)` as the final defence against duplicates, including simultaneous requests.
- Interactive API documentation via Swagger UI at `/docs`.

---

## 3. Technology stack

| Technology | Purpose |
| ---------- | ------- |
| Python 3.12+ | Language |
| FastAPI | Web framework / REST API |
| SQLite | Embedded database (no separate server needed) |
| SQLAlchemy 2.x | ORM and database access |
| Pydantic v2 | Request/response validation and serialization |
| pydantic-settings | Configuration from environment / `.env` |
| Uvicorn | ASGI server to run the application |
| Pytest | Automated test framework |
| HTTPX | HTTP client used by the test client |

Actual dependencies in `requirements.txt`:

```
fastapi>=0.115
uvicorn[standard]>=0.30
sqlalchemy>=2.0
pydantic>=2.7
pydantic-settings>=2.3
pytest>=8.0
httpx>=0.27
```

---

## 4. Project structure

This matches the current repository. Note that the database layer is a single file, `app/database.py`, not an `app/database/` package.

```
bookmark-service/
├── app/
│   ├── __init__.py
│   ├── main.py                     # FastAPI app, exception handlers, /health
│   ├── database.py                 # SQLAlchemy engine, session factory, Base, create_tables()
│   ├── core/
│   │   ├── __init__.py
│   │   └── config.py               # Settings (pydantic-settings)
│   ├── models/
│   │   ├── __init__.py
│   │   └── bookmark.py             # Bookmark ORM model + unique constraint
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── bookmark.py             # BookmarkCreate / BookmarkRead + URL normalization
│   ├── repositories/
│   │   ├── __init__.py
│   │   └── bookmark_repository.py  # Data access queries
│   ├── services/
│   │   ├── __init__.py
│   │   └── bookmark_service.py     # Business logic (duplicates, ownership flow)
│   └── routers/
│       ├── __init__.py
│       └── bookmark_router.py      # /bookmarks endpoints + X-User-Id dependency
├── tests/
│   ├── __init__.py
│   ├── conftest.py                 # Clean database fixture + TestClient
│   ├── test_bookmark_creation.py
│   ├── test_bookmark_validation.py
│   ├── test_bookmark_retrieval.py
│   ├── test_bookmark_deletion.py
│   └── test_bookmark_duplicates.py
├── .env.example                    # (optional; see Environment configuration)
├── .gitignore
├── README.md
└── requirements.txt
```

Notes on the structure:

- `app/database.py` is a module (single file). It defines `engine`, `SessionLocal`, `Base`, `get_db`, and `create_tables()`.
- `app/models/__init__.py` is a package marker; the model lives in `app/models/bookmark.py`.
- `app/core/config.py` holds `Settings` and a cached `get_settings()`.

---

## 5. Architecture and responsibilities of each layer

The request flow is:

```
Client / HTTP Request -> Router -> Schema validation -> Service -> Repository -> Database
```

| Layer | File | Responsibility |
| ----- | ---- | -------------- |
| Models | `app/models/bookmark.py` | Defines the `bookmarks` table: `id`, `user_id`, `url`, `created_at`, and the `UniqueConstraint("user_id", "url")`. |
| Schemas | `app/schemas/bookmark.py` | Pydantic models that validate input and shape output. `BookmarkCreate` enforces URL rules and normalizes the URL. `BookmarkRead` serializes a bookmark (including from ORM objects via `from_attributes=True`). |
| Repositories | `app/repositories/bookmark_repository.py` | Runs the actual SQLAlchemy queries: create, get by id + owner, list by owner (newest first), find duplicate, delete. Translates database integrity errors for the service. |
| Services | `app/services/bookmark_service.py` | Business logic: check for an existing bookmark first; if found return it with `created=False`; otherwise insert. Handles the `IntegrityError` race by re-checking and returning the existing row. Enforces ownership by passing `user_id` into repository lookups. |
| Routers | `app/routers/bookmark_router.py` | Defines the four `/bookmarks` endpoints, the `X-User-Id` header dependency, and the correct `201` vs `200` response for creation. |
| Database | `app/database.py` | Creates the engine and session factory, defines `Base`, provides the `get_db` dependency, and creates tables on import/startup. |
| Core | `app/core/config.py` | Application settings (name, environment, database URL, URL length). |
| App entry | `app/main.py` | Builds the FastAPI app, registers the router, installs custom exception handlers (400 validation, 404, missing `X-User-Id`), and defines `/health`. |
| Tests | `tests/` | Verify behaviour against a clean database per test. |

Design note: validation happens at the boundary (the Pydantic schema), business rules in the service, and data access in the repository, so the rest of the code can assume well-formed input.

---

## 6. Installation and setup

Requirements: Python 3.12+ (the project was developed and tested with Python 3.12) and pip.

From the project root:

```bash
cd bookmark-service
python -m venv .venv
```

Activate the virtual environment:

- macOS / Linux:
  ```bash
  source .venv/bin/activate
  ```
- Windows (Command Prompt):
  ```bat
  .venv\Scripts\activate.bat
  ```
- Windows (PowerShell):
  ```powershell
  .venv\Scripts\Activate.ps1
  ```

Install dependencies:

```bash
pip install -r requirements.txt
```

---

## 7. Virtual environment creation and activation

See the commands in "Installation and setup" above. In short:

```bash
python -m venv .venv
source .venv/bin/activate        # macOS / Linux
```

You should see `(.venv)` at the start of your shell prompt when it is active. The `.gitignore` excludes `.venv/` so it is not committed.

---

## 8. Dependency installation

With the virtual environment active:

```bash
pip install -r requirements.txt
```

This installs FastAPI, Uvicorn, SQLAlchemy, Pydantic, pydantic-settings, Pytest, and HTTPX (as listed in `requirements.txt`). To upgrade all packages first:

```bash
pip install --upgrade pip
```

---

## 9. Environment configuration

The application reads settings from `app/core/config.py` using `pydantic-settings`. By default it looks for a `.env` file at the project root. If no `.env` exists, the built-in defaults are used.

Defaults:

| Setting | Default | Meaning |
| ------- | ------- | ------- |
| `app_name` | `Bookmark Service API` | Application title |
| `environment` | `development` | Environment name |
| `debug` | `False` | Debug flag |
| `database_url` | `sqlite:///./bookmarks.db` | SQLite database file |
| `max_url_length` | `2000` | Declared setting (see Limitations — the validator uses a module constant) |
| `default_page_size` | `50` | Declared setting (not currently applied — see Limitations) |

An `.env` file is optional and is git-ignored (`.env` in `.gitignore`). You can create one, for example `.env.example` content:

```dotenv
DATABASE_URL=sqlite:///./bookmarks.db
ENVIRONMENT=development
```

> Note: a `.env.example` file is not currently present in the repository; the table above documents the keys the settings class reads. You can create a `.env` with any of these keys to override defaults.

The database file `bookmarks.db` is created automatically and is git-ignored (`*.db`).

---

## 10. Running the application

From the project root, with the virtual environment active:

```bash
uvicorn app.main:app --reload
```

By default Uvicorn listens on `http://127.0.0.1:8000`.

Useful URLs once running:

- Swagger UI: <http://127.0.0.1:8000/docs>
- ReDoc: <http://127.0.0.1:8000/redoc>
- OpenAPI JSON: <http://127.0.0.1:8000/openapi.json>
- Health check: <http://127.0.0.1:8000/health> → `{"status": "ok"}`

On startup the application creates the `bookmarks` table if it does not exist.

---

## 11. API documentation using Swagger UI

The fastest way to explore the API is the built-in Swagger UI:

1. Start the server (see "Running the application").
2. Open <http://127.0.0.1:8000/docs>.
3. Expand an endpoint, click "Try it out", and provide the request.
4. For bookmark endpoints, add the `X-User-Id` header in the "Try it out" panel (it is declared as a header parameter).

The OpenAPI schema is also available at `/openapi.json`.

---

## 12. API endpoints and HTTP methods

Base path: `/bookmarks`

| Method | Endpoint | Description | Success status | Error status |
| ------ | -------- | ----------- | -------------- | ------------ |
| `POST` | `/bookmarks` | Create a bookmark for the caller | `201 Created` (new) or `200 OK` (duplicate, existing) | `400` |
| `GET` | `/bookmarks` | List the caller's bookmarks (newest first) | `200 OK` (array; `[]` if none) | `400` if `X-User-Id` missing/empty |
| `GET` | `/bookmarks/{bookmark_id}` | Retrieve one of the caller's bookmarks | `200 OK` | `404` if not found or not owned; `400` if id/identity invalid |
| `DELETE` | `/bookmarks/{bookmark_id}` | Delete one of the caller's bookmarks | `204 No Content` | `404` if not found or not owned |

Additional endpoint:

| Method | Endpoint | Description | Success status |
| ------ | -------- | ----------- | -------------- |
| `GET` | `/health` | Health check (no `X-User-Id` required) | `200 OK` → `{"status": "ok"}` |

Request details:

- **Create** request body:
  ```json
  { "url": "https://example.com/page" }
  ```
  Required header: `X-User-Id`.
- **List / Get / Delete** require the `X-User-Id` header and take no request body.
- `{bookmark_id}` is an integer path parameter.
- The `POST /bookmarks` route is registered with an empty path (`""`) under the `/bookmarks` prefix, so the client path is exactly `/bookmarks` (no trailing slash required).

---

## 13. Request and response examples

### 13.1 Create a bookmark (new → 201)

```bash
curl -i -X POST http://127.0.0.1:8000/bookmarks \
  -H "X-User-Id: user-1" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com/page"}'
```

Example response (`201 Created`):

```json
{
  "id": 1,
  "user_id": "user-1",
  "url": "https://example.com/page",
  "created_at": "2026-12-19T06:00:12.995316"
}
```

The URL is normalized before storage (see Section 18). For example, `HTTPS://Example.COM/Page` is stored as `https://example.com/Page`.

### 13.2 Create a duplicate (200 OK, existing bookmark)

```bash
curl -i -X POST http://127.0.0.1:8000/bookmarks \
  -H "X-User-Id: user-1" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com/page"}'
```

Example response (`200 OK`) — same `id` as the first request:

```json
{
  "id": 1,
  "user_id": "user-1",
  "url": "https://example.com/page",
  "created_at": "2026-12-19T06:00:12.995316"
}
```

Only one row exists for that caller and normalized URL.

### 13.3 List my bookmarks (200 OK)

```bash
curl http://127.0.0.1:8000/bookmarks -H "X-User-Id: user-1"
```

Example response (`200 OK`), newest first:

```json
[
  {
    "id": 2,
    "user_id": "user-1",
    "url": "https://example.com/b",
    "created_at": "2026-12-19T06:01:00.000000"
  },
  {
    "id": 1,
    "user_id": "user-1",
    "url": "https://example.com/a",
    "created_at": "2026-12-19T06:00:12.995316"
  }
]
```

For a caller with no bookmarks, the response is `200 OK` with `[]`.

### 13.4 Retrieve a bookmark (200 OK)

```bash
curl http://127.0.0.1:8000/bookmarks/1 -H "X-User-Id: user-1"
```

Example response (`200 OK`):

```json
{
  "id": 1,
  "user_id": "user-1",
  "url": "https://example.com/a",
  "created_at": "2026-12-19T06:00:12.995316"
}
```

### 13.5 Delete a bookmark (204 No Content)

```bash
curl -i -X DELETE http://127.0.0.1:8000/bookmarks/1 -H "X-User-Id: user-1"
```

Example response (`204 No Content`) with an empty body. A subsequent `GET /bookmarks/1` returns `404`.

### 13.6 Health check (200 OK)

```bash
curl http://127.0.0.1:8000/health
```

```json
{"status": "ok"}
```

---

## 14. All documented HTTP status codes

| Status | Meaning in this API | When it happens |
| ------ | ------------------- | --------------- |
| `200 OK` | Request succeeded | Duplicate create returns the existing bookmark; list returns an array (possibly empty); get returns a bookmark; health check returns `{"status": "ok"}`. |
| `201 Created` | A new bookmark was created | Successful `POST /bookmarks` that inserted a new row. |
| `204 No Content` | Deleted successfully, no body | Successful `DELETE /bookmarks/{bookmark_id}`. |
| `400 Bad Request` | Invalid input | Missing/empty/whitespace/non-string URL, unsupported scheme, hostless URL, URL over 2000 characters, unknown fields, malformed JSON, or missing/empty `X-User-Id`. The body is a structured `validation_failed` object naming fields. |
| `404 Not Found` | Resource not found (or not owned) | `GET`/`DELETE` on a bookmark id that does not exist **or belongs to another caller**. Also returned for a deleted id. |

There is no `403` in this API: attempting to access or delete another user's bookmark returns `404`, not `403`.

---

## 15. URL validation rules

Validation is applied to the `url` field in `BookmarkCreate` before any data is written. Rules (in the order the validator applies them):

1. **Must be a string.** A number, object, array, `null`, etc. → `400`, message `must be a string`.
2. **Must not be empty or whitespace-only.** `""` or `"   "` → `400`, message `must not be empty`.
3. **Maximum length: 2,000 characters.** A URL longer than 2,000 characters → `400`, message `must be at most 2000 characters`. Exactly 2,000 characters is accepted (when otherwise valid).
4. **Must start with `http://` or `https://`** (case-insensitive). Anything else (e.g. `ftp://`, `javascript:`, or a bare `example.com`) → `400`, message `URL must start with http:// or https://`.
5. **Must have a non-empty host.** E.g. `https://` or `https:///path` → `400`, message `URL must have a non-empty host`.

Additional behavior:

- Unknown fields in the JSON body are rejected (`400`) because the schema forbids extra properties. The message is `is not an allowed field` and the field name is included.
- When more than one problem is present, the response includes all reported field errors together (see Section 17).
- The length check is applied to the incoming string before normalization. The accepted maximum is 2,000 characters.

### 15.1 Length boundaries

| Input length | Result |
| ------------ | ------ |
| 2,000 characters (otherwise valid) | Accepted (`201`) |
| 2,001 characters | `400` |
| 2,048 characters | `400` |

These boundaries are covered by the test suite (`test_url_exactly_2000_chars_is_accepted` and `test_url_too_long_returns_400`).

---

## 16. Error response format

Validation errors return HTTP `400` with this structure:

```json
{
  "error": "validation_failed",
  "fields": {
    "url": "must not be empty"
  }
}
```

- `error` is always the string `validation_failed` for input/identity problems.
- `fields` is an object mapping the problematic field name (or header name) to a message.
- Multiple problems appear as multiple entries in `fields`.

Example with multiple problems (invalid `url` and an unknown field):

```json
{
  "error": "validation_failed",
  "fields": {
    "url": "URL must start with http:// or https://",
    "extra": "is not an allowed field"
  }
}
```

Missing `X-User-Id`:

```json
{
  "error": "validation_failed",
  "fields": {
    "X-User-Id": "is required"
  }
}
```

Malformed JSON (for example `{not json`) also returns `400` with `error: "validation_failed"` (the body is reported under a `body` key).

Not-found responses use a different shape:

```json
{
  "error": "not_found",
  "message": "Bookmark 9999 not found"
}
```

> Note: a non-dict JSON body (e.g. a JSON array or string) and some edge parsing cases may surface under a `body` key rather than `url`. The main contract is: invalid input → `400` with `error: "validation_failed"` and field-named messages.

---

## 17. Duplicate bookmark prevention and URL normalization strategy

Duplicates are detected per caller, using a **normalized** URL.

### 17.1 Normalization rules

`normalize_url` in `app/schemas/bookmark.py`:

1. Trims surrounding whitespace from the whole URL.
2. Lowercases the scheme (`http`/`https`).
3. Lowercases the hostname (and keeps any port).
4. Preserves the path case (so `/Products` and `/products` are different).
5. Preserves query parameters and fragments (including their case).

Userinfo (the `user:pass@` part) is dropped during normalization; the host and path are kept.

Examples:

| First URL | Second URL | Same bookmark? | Why |
| --------- | ---------- | -------------- | --- |
| `HTTPS://EXAMPLE.COM` | `https://example.com` | Yes | Scheme and host lowercased |
| `https://example.com/Products` | `https://example.com/products` | No | Path case preserved |
| Same URL, different callers | Same URL | No | Duplicate scope includes `user_id` |

### 17.2 Duplicate detection flow

1. On `POST /bookmarks`, the service looks for an existing row with the same `user_id` and normalized `url`.
2. If found → return that bookmark with `200 OK` (no new row).
3. If not found → insert; on success return `201 Created`.
4. If an `IntegrityError` occurs (another request inserted the same caller+URL concurrently), the service re-queries and returns the existing row with `200 OK` instead of failing.

The database also enforces `UNIQUE (user_id, url)` (`uq_bookmarks_user_id_url`) as the final defence.

### 17.3 Status codes for duplicates

| Scenario | Status | Body |
| -------- | ------ | ---- |
| First create (new) | `201 Created` | The new bookmark |
| Repeated create (same caller + normalized URL) | `200 OK` | The existing bookmark (same `id`) |
| Same URL, different caller | `201 Created` | A new bookmark for that caller |

Only one database row exists for a given `(user_id, normalized url)`.

---

## 18. Caller identification using X-User-Id

The caller is identified by the `X-User-Id` HTTP request header:

```
X-User-Id: user-123
```

- The header is required for all `/bookmarks` endpoints.
- If the header is missing or empty/whitespace-only, the API returns `400` with `fields: {"X-User-Id": "is required"}`.
- The header value is trimmed before use.

This is a **demonstration identity**, not real authentication. See Section 22 for why this is not production authentication.

---

## 19. Ownership and access control behaviour

Every bookmark belongs to a `user_id`. All operations scope queries by the caller:

- **List** returns only the caller's bookmarks.
- **Get** and **Delete** look up the bookmark by both `id` and `user_id`.
- If a bookmark does not exist or belongs to another caller, the result is `404 Not Found` — the API does not reveal whether the id exists for someone else.

Consequences (all covered by tests):

- Another caller's `GET /bookmarks/{id}` → `404`.
- Another caller's `DELETE /bookmarks/{id}` → `404`, and the original owner can still access it afterwards.
- A deleted id returns `404` on subsequent get/delete.

---

## 20. Running automated tests

From the project root, with the virtual environment active:

```bash
pip install -r requirements.txt
pytest
```

Or, if `pytest` is not on your PATH directly:

```bash
python -m pytest
```

Run a single file:

```bash
pytest tests/test_bookmark_validation.py
```

Run with verbose output:

```bash
pytest -v
```

Test setup: `tests/conftest.py` provides an autouse fixture that drops and recreates the database tables before each test, and a `client` fixture that overrides the database dependency with a fresh session and uses FastAPI's `TestClient`. Each test therefore starts from a clean database.

---

## 21. Test coverage and verified test results

The suite contains **28 tests** across five files, all passing at the time of writing:

```text
28 passed
```

Coverage by file (actual test files):

| File | Number of tests | What it covers |
| ---- | --------------- | -------------- |
| `tests/test_bookmark_creation.py` | 1 | Create a valid bookmark; response body; the row exists in the database with the right `user_id`/`url`. |
| `tests/test_bookmark_validation.py` | 14 | Missing/empty/whitespace/non-string URL; invalid URL; hostless URL; unsupported scheme; URL too long; exactly 2000 chars accepted; unknown field; multiple invalid fields returned together; malformed JSON; missing `X-User-Id`; no validation error produces a 500. |
| `tests/test_bookmark_retrieval.py` | 5 | Empty list for a new user; list returns only own bookmarks; get existing; get nonexistent returns `404`; cannot get another user's bookmark (`404`). |
| `tests/test_bookmark_deletion.py` | 3 | Delete existing (and verify it is gone); delete nonexistent returns `404`; cannot delete another user's bookmark (`404`) and it still exists for the owner. |
| `tests/test_bookmark_duplicates.py` | 5 | Duplicate returns `200` with the same bookmark; duplicate after normalization; only one row after duplicate; path case preserved (not a duplicate); different callers can share a URL. |

Total: 1 + 14 + 5 + 3 + 5 = **28 tests**.

Note: this is a description of what the tests assert, not a formal coverage percentage. No coverage tool (e.g. `pytest-cov`) is included in `requirements.txt`.

---

## 22. Design decisions

- **HTTP 400 instead of FastAPI's default 422.** A custom `RequestValidationError` handler converts validation failures into `400` with a field-named body, matching the assignment requirement.
- **404 instead of 403 for other users' resources.** Returns `404` to avoid revealing whether a bookmark id exists for another caller. This is a deliberate simplification for the assignment; real systems often combine authentication with authorization and may return `403` or `404` depending on policy.
- **Normalized URL stored and compared.** The schema normalizes before storage, and the repository compares the stored normalized value, so duplicates are consistent even across clients that differ in case/whitespace.
- **Unique constraint as the last line.** The `(user_id, url)` unique constraint prevents duplicates even if application logic is bypassed, and the service handles the resulting `IntegrityError` gracefully (returns the existing row with `200`).
- **SQLite for portability.** No external database server is required; a reviewer can run the whole project with pip and uvicorn.
- **Layered structure.** Router → schema validation → service → repository → database keeps concerns separated and makes the business rules explicit and testable.
- **Static-ish config via pydantic-settings.** Settings are centralized with sensible defaults and optional `.env` overrides.

---

## 23. Limitations and future improvements

- **`X-User-Id` is not authentication.** It is a plain header that any client can set to any value. There are no tokens, sessions, passwords, or verification. In production, use a real authentication scheme (e.g. OAuth2/JWT or session cookies) and derive the user identity from the verified credential, never from a client-supplied header alone.
- **No pagination.** `GET /bookmarks` returns all of the caller's bookmarks. The `default_page_size` setting exists but is not applied; adding limit/offset or cursor pagination would be the next step.
- **`max_url_length` setting is not wired to the validator.** The validator uses the module constant `MAX_URL_LENGTH = 2000` in `app/schemas/bookmark.py`; the `Settings.max_url_length` value is not read by the schema. They currently agree at 2000, but changing the setting alone would not change validation.
- **No pagination/filtering/sorting options** beyond the built-in newest-first ordering.
- **No update/rename endpoint.** Only create, list, get, and delete are implemented.
- **No rate limiting, request size limits, or security headers** are configured.
- **No HTTPS/TLS termination.** Uvicorn is typically placed behind a reverse proxy (e.g. Nginx) in production.
- **SQLite concurrency.** SQLite is fine for development/low traffic; high-concurrency writes may need a client/server database.
- **No automated tests for concurrent duplicate requests.** The service handles the `IntegrityError` race, but the test suite does not include a concurrency test.
- **Response `created_at` format** is the SQLAlchemy/Pydantic datetime serialization (ISO-style string without explicit timezone design in the response examples); timezone handling is not enforced beyond storing a UTC-aware default in the model.
- **No API versioning** (e.g. `/api/v1`).

---

## 24. Quick reference

- Create: `POST /bookmarks` with `X-User-Id` and `{"url": "..."}` → `201` new, `200` duplicate.
- List: `GET /bookmarks` with `X-User-Id` → `200` array.
- Get: `GET /bookmarks/{id}` with `X-User-Id` → `200` or `404`.
- Delete: `DELETE /bookmarks/{id}` with `X-User-Id` → `204` or `404`.
- Health: `GET /health` → `200 {"status": "ok"}`.
- Docs: `/docs` (Swagger UI), `/redoc`, `/openapi.json`.
- Invalid input: `400` with `{"error": "validation_failed", "fields": {...}}`.