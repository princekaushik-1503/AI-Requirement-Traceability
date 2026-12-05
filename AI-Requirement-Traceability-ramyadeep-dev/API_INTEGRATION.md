# API integration contract

Base URL for local development: `http://127.0.0.1:8001`. Swagger UI is `/docs`; the generated OpenAPI document is `/openapi.json`. All JSON APIs are under `/api/v1`.

## For Pavan: client integration

Register once and log in using OAuth2 form encoding:

```http
POST /api/v1/auth/register
Content-Type: application/json

{"email":"student@example.org","password":"a-long-local-demo-password"}
```

```http
POST /api/v1/auth/login
Content-Type: application/x-www-form-urlencoded

username=student%40example.org&password=a-long-local-demo-password
```

Login returns:

```json
{"access_token":"<signed JWT>","token_type":"bearer","expires_in":3600}
```

Attach `Authorization: Bearer <access_token>` to protected calls. Create a project with `POST /api/v1/projects` and JSON `{ "name": "Library System", "description": "..." }`. Create a requirement with `POST /api/v1/projects/{project_id}/requirements` and `{ "title": "...", "description": "...", "priority": "medium", "status": "draft" }`.

Upload `.py` or `.zip` with multipart field `file` to `/api/v1/projects/{project_id}/source-uploads`. Test code uses `/test-uploads`. Responses identify the snapshot with `id` (use this value as `snapshot_id` in subsequent queries), along with SHA-256 and file/component/dependency/test counts. Read project data through `/requirements`, `/files`, `/components`, `/dependencies`, `/tests`, `/traceability-links`, and `/changes` subroutes. Component, dependency, and test lists use offset pagination with `limit` and `offset`.

Example uploads with `curl` (run from the backend directory; replace the project ID and token with values from your session):

```powershell
curl.exe -X POST "http://127.0.0.1:8001/api/v1/projects/4/source-uploads" `
  -H "Authorization: Bearer $token" `
  -F "file=@demo\fixtures\source\auth_service.py"

curl.exe -X POST "http://127.0.0.1:8001/api/v1/projects/4/test-uploads" `
  -H "Authorization: Bearer $token" `
  -F "file=@demo\fixtures\tests\test_auth_service.py"
```

These examples upload one Python file each. The repository demo uploads both source files and both test files together by creating ZIP archives in memory. Keep the access token in process memory and do not paste it into shared logs or source files.

### Traceability matrix data

There is no combined Traceability Matrix endpoint yet. Pavan can retrieve the project's requirements, components, test inventory, and links, then join records by their stable numeric IDs. The links endpoint returns this shape:

```json
[
  {
    "id": 31,
    "project_id": 4,
    "requirement_id": 12,
    "code_component_id": 87,
    "test_case_id": null,
    "origin": "manual",
    "provenance": "Reviewed against the current source snapshot",
    "active": true,
    "created_by": 5,
    "created_at": "2026-10-18T10:30:00Z"
  }
]
```

Each row targets exactly one code component or test case. Use `origin` and `provenance` visibly so manually reviewed links are not presented as AI predictions. A client matrix row can be assembled as `{requirement, target, target_type, origin, provenance}` by looking up `requirement_id` in the requirement list and the target ID in the component or test-case list.

The IDs and timestamps in the examples are illustrative; use IDs and timestamps returned by the running API.

Updating requirement text uses `PATCH /api/v1/requirements/{requirement_id}` with `{ "description": "...", "change_note": "...", "title": "optional", "priority": "optional", "status": "optional" }`. It appends a version; it never overwrites old version text. Read versions from `/requirements/{id}/versions`; compare two with `/requirements/{id}/versions/compare?from_version=1&to_version=2`. Comparison is deterministic unified text diff, not semantic analysis.

Version history is a JSON array ordered by `version_number`:

```json
[
  {
    "id": 40,
    "requirement_id": 12,
    "version_number": 1,
    "description": "The system shall issue a six-digit OTP valid for 10 minutes.",
    "change_note": "Initial version",
    "created_by": 5,
    "created_at": "2026-10-18T10:30:00Z"
  },
  {
    "id": 44,
    "requirement_id": 12,
    "version_number": 2,
    "description": "The system shall issue a six-digit OTP valid for 5 minutes.",
    "change_note": "Shortened OTP validity to 5 minutes.",
    "created_by": 5,
    "created_at": "2026-10-18T11:00:00Z"
  }
]
```

The example IDs and timestamps above are illustrative. The returned `description` and version numbers are persisted values from the API.

Create a manually reviewed relationship with `POST /api/v1/projects/{project_id}/traceability-links`:

```json
{"requirement_id":12,"code_component_id":87,"provenance":"Reviewed against the current source snapshot"}
```

Exactly one target is allowed: `code_component_id` or `test_case_id`. The service sets `origin` to `manual`; there is no score field. Deleting a link deactivates it and writes change history rather than erasing it.

Errors use an envelope such as:

```json
{"error":{"code":"HTTP_404","message":"Project was not found.","request_id":"..."}}
```

## For Prince: future AI-module boundary (pending)

The AI/NLP engine is not present, and this backend does not generate suggestions, confidence scores, embeddings, drift labels, or impact predictions. Prince can retrieve versioned requirements from `/api/v1/requirements/{id}/versions` and source inventory from `/api/v1/projects/{id}/components`, `/dependencies`, and `/tests` using project-scoped JWT authorization.

For each extracted component, the API returns stable `id`, `snapshot_id`, `source_file_id`, `component_key`, `component_type`, `name`, `qualified_name`, `parent_class`, `arguments`, `line_number`, and `end_line_number`. Dependencies include stable IDs, source/target component IDs when statically resolvable, `dependency_type`, `target_name`, and source line. Test inventory includes stable test-case ID, snapshot/file IDs, qualified test name, detected framework, and source line range. Filter component/dependency/test queries by `snapshot_id` to keep an analysis tied to one upload.

Proposed future **input contract** to Prince's separate analysis module:

```json
{
  "project_id": 4,
  "requirement": {"id": 12, "version": 2, "text": "..."},
  "components": [{"id": 87, "snapshot_id": 9, "qualified_name": "pkg.Service.run", "component_type": "method", "source_file_id": 53, "line_number": 18, "end_line_number": 24}],
  "dependencies": [{"source_component_id": 87, "target_component_id": 81, "dependency_type": "calls"}]
}
```

Proposed **output contract** for a future reviewed suggestion exchange:

```json
{
  "suggestions": [{
    "requirement_id": 12,
    "requirement_version": 2,
    "target_type": "code_component",
    "target_id": 87,
    "score": 0.0,
    "rationale": "Model-generated explanation",
    "model_id": "provider/model/version",
    "method_version": "trace-link-method-v1"
  }]
}
```

This is a coordination contract only; the sample number is a type illustration, not an output or result. A future integration must provide its actual model provenance and validation. The present API accepts only user-created links; no AI ingestion endpoint is enabled yet. A team decision is needed on whether reviewed AI suggestions should be persisted as `origin=ai` or remain external.

Before integration, Prince and the team must agree on score meaning and range, whether scores are calibrated probabilities or ranking values, model and method version fields, evidence requirements (component/test IDs and source lines), treatment of obsolete snapshots, and the review/persistence flow. This backend currently stores manual links only; the proposed AI output schema is not an implemented request model or route.
