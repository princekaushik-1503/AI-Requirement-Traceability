# Login and OTP API demo

This fixture exercises the existing Requirement Traceability API. It creates two requirements, uploads a two-file Python source archive and a two-file test archive, creates manual traceability links, changes the OTP validity requirement from ten to five minutes, and retrieves the deterministic text diff and change history.

The API stores demo records permanently in whichever PostgreSQL database it is configured to use. Use only a dedicated database whose name ends in _test. Never run the commands with the main application database URL. The fixture's Python files are parsed as text by the service; uploaded code and tests are never executed. Test entries are detected and catalogued, not run as tests. The source is illustrative and is not production authentication code.

## Start an isolated demo API

Open PowerShell in this backend checkout. Create a local .env from .env.example if needed, then set the test database URL in it. The commands below load the test URL without printing it and refuse to continue unless the database name ends in _test:

```powershell
$line = Get-Content .env | Where-Object { $_ -match '^TRACEABILITY_TEST_DATABASE_URL=' } | Select-Object -Last 1
if (-not $line) { throw 'TRACEABILITY_TEST_DATABASE_URL is missing from local .env' }
$env:TRACEABILITY_DATABASE_URL = $line.Substring('TRACEABILITY_TEST_DATABASE_URL='.Length)
$databaseIsTest = .\.venv\Scripts\python.exe -c "import os, urllib.parse; p=urllib.parse.urlparse(os.environ['TRACEABILITY_DATABASE_URL']); raise SystemExit(0 if p.path.rstrip('/').endswith('_test') else 1)"
if ($LASTEXITCODE -ne 0) { throw 'Refusing to start demo unless the configured database name ends in _test' }
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8002 --env-file .env
```

Keep this terminal open. In a second PowerShell window, open the same backend checkout and run:

```powershell
.\.venv\Scripts\python.exe demo\run_demo.py
```

Enter a demo email and password when prompted. Password input is hidden; the script never prints the password or JWT. The first run registers the user. If the account already exists, it logs in. It prints the generated project ID; retain that ID for restart verification. Each run creates a new timestamped project in the configured test database.

## Verify persistence after restart

Stop Uvicorn with Ctrl+C. Start it again using the same isolated-database startup block above. Then run from the backend checkout:

```powershell
.\.venv\Scripts\python.exe demo\run_demo.py --verify-project PROJECT_ID
```

Enter the same demo account email and password. The script reads the saved project, requirements, versions, links, and change history through authenticated API requests.

## What the results mean

- The requirements receive backend-generated stable IDs; the script uses those IDs in links.
- Components, imports/calls, and test candidates come from Python AST parsing. They are static inventory, not runtime behavior or proof that tests pass.
- Traceability links are explicitly marked origin=manual and carry human-readable provenance.
- Version comparison is a deterministic unified text diff. It does not infer semantic requirement drift or identify impacted code automatically.
- The second account check demonstrates project ownership isolation by expecting HTTP 404.

See API_INTEGRATION.md for the existing client and pending AI integration contracts.
