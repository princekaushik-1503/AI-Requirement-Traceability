# Requirement Traceability Backend

This is a separate FastAPI application for Ramyadeep's backend assignment. It lives beside the existing `Backend/` data-drift service and does not import, modify, or reuse that application's SQLite database or Streamlit frontend.

## Implemented scope

The service provides PostgreSQL-backed accounts and project ownership, versioned software requirements, immutable Python source snapshots, AST-derived code structure and dependencies, test inventory, manually created requirement-to-code/test links, and an append-only project change history. It never executes or imports uploaded source. It does not provide requirement embeddings, AI similarity, AI drift detection, impact prediction, risk scoring, or frontend components.

## Architecture

```text
Pavan's future client / Prince's future analysis service
               | HTTPS/JSON + Bearer JWT; multipart uploads
               v
RequirementTraceability/app/main.py (FastAPI, /api/v1)
    |-- routers: authentication, projects, requirements, source, traceability
    |-- code_parser.py (Python AST; static only)
    |-- services/source_ingest.py (safe validation and persistence)
    v
SQLAlchemy session -> PostgreSQL
Alembic migrations -> versioned relational schema
```

The API binds to port **8001** by default in Docker. FastAPI publishes interactive docs at `/docs` and its OpenAPI JSON at `/openapi.json` once the service is running.

## Relational data model

- `users`: normalized unique email, salted scrypt password hash, active state.
- `projects`: owner foreign key, unique project name per owner, timestamps.
- `requirements`: stable UUID-like public ID, project, title and status/priority metadata.
- `requirement_versions`: immutable text snapshots, monotonic version number, author and timestamp.
- `source_snapshots`: project, uploader, original archive name, upload kind, SHA-256 and timestamp.
- `uploaded_source_files`: relative path, source SHA-256, UTF-8 source text and snapshot association.
- `code_components`: module/class/function/async-function/method records, qualified name, arguments and line range.
- `extracted_dependencies`: import, inheritance and statically identifiable call edges; unresolved targets remain named with a null component reference.
- `test_cases`: pytest-style functions and unittest-style methods tied to source snapshots.
- `traceability_links`: requirement to exactly one code component or test case, provenance, manual origin and active state.
- `change_history`: append-only project events for project edits, requirement versions, source uploads and trace-link changes.

Foreign keys restrict deletion to protect the history. Unique keys prevent duplicate requirement versions and duplicate component keys within a snapshot. Traceability deactivation is soft; prior records remain queryable.

## Requirements and configuration

Python 3.13 is supported. Runtime dependencies are isolated in this directory's `requirements.txt`; test tooling is in `requirements-dev.txt`. PostgreSQL is mandatory. The app rejects SQLite URLs.

From the exported backend directory (replace the example path with your checkout location):

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

Create a local environment file and set a strong random JWT secret:

```powershell
Copy-Item .env.example .env
$bytes = [Security.Cryptography.RandomNumberGenerator]::GetBytes(48)
$env:TRACEABILITY_JWT_SECRET = [Convert]::ToBase64String($bytes)
```

Update `.env` with that secret, a local PostgreSQL URL, and a local-only database password. `.env` is ignored by this folder's `.gitignore` and must not be committed.

`TRACEABILITY_DATABASE_URL` must use `postgresql+psycopg://...`. `TRACEABILITY_JWT_SECRET` must be at least 32 bytes. Configure `TRACEABILITY_CORS_ORIGINS` as a comma-separated allowlist for Pavan's client. Upload defaults are 2 MiB per `.py`, 10 MiB per ZIP, 25 MiB total unpacked Python source, 250 ZIP entries, and a 100:1 maximum compression ratio for Python entries.

### PostgreSQL with Docker Compose

Docker Compose is an optional local setup and does not deploy to a cloud service:

```powershell
Set-Location 'C:\path\to\RTM_Backend_Handoff'
Copy-Item .env.example .env
# Edit .env: set POSTGRES_PASSWORD and TRACEABILITY_JWT_SECRET to strong values.
docker compose up --build
```

The API container waits for PostgreSQL, runs `alembic upgrade head`, and listens on `http://127.0.0.1:8001`. The database is stored in the named `traceability_postgres_data` volume. Protect that volume and its credentials as project data.

For a hosted deployment, inject secrets through the platform's secret store, use a dedicated PostgreSQL role without superuser privileges, keep the database on a private network, serve the API behind a TLS-terminating reverse proxy, and set only the actual frontend origins in CORS. Schedule and verify PostgreSQL backups before migrations. These files prepare deployment; no cloud environment has been configured or deployed.

### Local PostgreSQL startup

Create a PostgreSQL database named `traceability`, set the variables from `.env`, then:

```powershell
Set-Location 'C:\path\to\RTM_Backend_Handoff'
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --env-file .env
```

Migrations are explicit; the API does not silently create or migrate schema at startup. Take a database backup before applying future migrations. The initial migration creates missing objects and refuses destructive downgrades.

## Authentication

`POST /api/v1/auth/register` accepts JSON `{ "email": "person@example.org", "password": "at-least-10-characters" }`. `POST /api/v1/auth/login` accepts OAuth2 form fields `username` and `password` and returns an HS256 JWT. Send it as `Authorization: Bearer <access_token>`. `/api/v1/auth/me` verifies the token. Passwords are scrypt-hashed with independent random salts; tokens expire according to `TRACEABILITY_JWT_EXPIRY_MINUTES`.

All project-scoped routes check ownership. A project owned by another user is returned as 404 to avoid disclosing its existence.

## API outline

All business routes are versioned under `/api/v1` and return structured error bodies shaped like `{"error":{"code":"HTTP_404","message":"...","request_id":"..."}}`. Request-validation errors also include field details.

- `GET /health`
- `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `GET /api/v1/auth/me`
- `POST /api/v1/projects`, `GET /api/v1/projects`, `GET /api/v1/projects/{id}`, `PATCH /api/v1/projects/{id}`
- `GET /api/v1/projects/{id}/requirements`, `POST /api/v1/projects/{id}/requirements`
- `GET /api/v1/requirements/{id}`, `PATCH /api/v1/requirements/{id}` (appends a new version)
- `GET /api/v1/requirements/{id}/versions`, `GET /api/v1/requirements/{id}/versions/{version}`, `GET /api/v1/requirements/{id}/versions/compare?from_version=1&to_version=2`
- `POST /api/v1/projects/{id}/source-uploads` and `/test-uploads` (multipart field `file`, `.py` or `.zip`)
- `GET /api/v1/projects/{id}/files`, `/components`, `/dependencies`, `/tests`, `/changes`
- `GET /api/v1/source-snapshots/{id}`, `/files`, `/files/{file_id}`
- `GET /api/v1/test-cases/{id}`
- `POST /api/v1/projects/{id}/traceability-links`, `GET /api/v1/projects/{id}/traceability-links`, and detail/soft-delete routes

Exact request and response schemas are available from `/docs` and `/openapi.json` when running. A generated snapshot is committed as `openapi.json`; after adding routes, refresh it from this directory with `.\.venv\Scripts\python.exe -m app.export_openapi --force`. See [API_INTEGRATION.md](API_INTEGRATION.md) for client examples and the pending AI-module boundary.

## Static analysis boundaries

Python's AST parser extracts modules, class and function definitions, async functions, methods, qualified names, argument names, source ranges, and imports. It stores direct inheritance and call references. Calls are resolved to an in-snapshot component only when there is one unambiguous static name match. Dynamic dispatch, reflection, monkey patching, runtime imports, dependency injection, alias semantics, and complete cross-language/runtime graphs are not resolved. No uploaded source is executed or imported. Tree-sitter is not used because Python's built-in AST covers this assigned parser scope.

## Tests

Run the backend tests from the exported backend directory. The PostgreSQL
acceptance test reads TRACEABILITY_TEST_DATABASE_URL from the process
environment and refuses to run unless the database name ends in _test. Add the
URL for your dedicated test database to your ignored local .env, then run:

    Set-Location 'C:\path\to\RTM_Backend_Handoff'
    $testDbSetting = Get-Content .env | Where-Object { $_ -match '^TRACEABILITY_TEST_DATABASE_URL=' } | Select-Object -First 1
    if (-not $testDbSetting) { throw 'TRACEABILITY_TEST_DATABASE_URL is missing from .env' }
    $env:TRACEABILITY_TEST_DATABASE_URL = $testDbSetting.Substring('TRACEABILITY_TEST_DATABASE_URL='.Length)
    .\.venv\Scripts\python.exe -m unittest discover -s tests -v
    Remove-Item Env:TRACEABILITY_TEST_DATABASE_URL

The acceptance test applies Alembic migrations to that dedicated test database
and adds uniquely named test records; it never drops tables. Do not point it at
the main traceability database, production, or a teammate database. Without
the variable, the PostgreSQL acceptance test is skipped and the static tests run.

The acceptance test applies Alembic migrations to that dedicated test database and adds uniquely named test records; it never drops tables. Do not set this variable to the main `traceability` database, a production database, or a teammate database. If you only want static parser/authentication tests, run the command without setting this variable; the PostgreSQL acceptance test will be skipped.

## Reproducible API demo

See [`demo/README.md`](demo/README.md) for a login/OTP traceability walkthrough that uses only the dedicated `_test` PostgreSQL database. The demo uploads illustrative Python and test fixtures through the actual API, records manual links, and compares two requirement versions. Uploaded files are parsed as static text; the application does not execute the uploaded code or test functions. The workflow does not perform semantic matching or AI impact analysis.

## Academic scope and integrations

This backend implements requirement management, version history, code/test inventories, and manually curated traceability records. It does not implement AI/NLP, semantic requirement matching, automatic drift detection, impact predictions, or frontend UI. The old data-drift project remains a separate application on port 8000.
