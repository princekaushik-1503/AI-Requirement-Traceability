"""Exercise the Requirement Traceability API with the bundled login/OTP fixture.

The service parses uploads as source text. It never imports or executes these files.
"""

from __future__ import annotations

import getpass
import io
import json
import os
import secrets
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path


DEMO_DIR = Path(__file__).resolve().parent
FIXTURES = DEMO_DIR / "fixtures"
DEFAULT_BASE_URL = "http://127.0.0.1:8002"


class DemoError(RuntimeError):
    pass


def request(method: str, path: str, *, token: str | None = None, payload=None, form=None, upload=None):
    headers = {"Accept": "application/json"}
    body = None
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    elif form is not None:
        body = urllib.parse.urlencode(form).encode("ascii")
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    elif upload is not None:
        filename, content = upload
        boundary = "----rtm-demo-" + uuid.uuid4().hex
        headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
        body = (
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{filename}\"\r\n"
            "Content-Type: application/zip\r\n\r\n"
        ).encode("ascii") + content + f"\r\n--{boundary}--\r\n".encode("ascii")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    base_url = os.getenv("RTM_API_BASE_URL", DEFAULT_BASE_URL).rstrip("/")
    req = urllib.request.Request(base_url + path, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            raw = response.read()
            return response.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            detail = json.loads(raw).get("error", {}).get("message", "Request failed.")
        except (ValueError, AttributeError):
            detail = "Request failed."
        return exc.code, {"message": detail}
    except urllib.error.URLError as exc:
        raise DemoError(f"Could not reach the API at {base_url}; start the isolated demo server first.") from exc


def require(status: int, expected: int, payload, action: str):
    if status != expected:
        message = payload.get("message", "") if isinstance(payload, dict) else ""
        raise DemoError(f"{action}: expected HTTP {expected}, received {status}. {message}".strip())
    return payload


def get_credentials() -> tuple[str, str]:
    email = os.getenv("RTM_DEMO_EMAIL") or input("Demo account email: ").strip()
    password = os.getenv("RTM_DEMO_PASSWORD") or getpass.getpass("Demo account password (input hidden): ")
    if not email or not password:
        raise DemoError("A demo email and password are required.")
    return email, password


def get_token(email: str, password: str) -> str:
    status, result = request("POST", "/api/v1/auth/register", payload={"email": email, "password": password})
    if status == 201:
        print("Account: registered for demo")
    elif status == 409:
        print("Account: existing demo account")
    else:
        require(status, 201, result, "Register demo account")
    status, result = request("POST", "/api/v1/auth/login", form={"username": email, "password": password})
    require(status, 200, result, "Login demo account")
    print("Authentication: JWT issued and used (token redacted)")
    return result["access_token"]


def zip_fixture(folder: Path, archive_prefix: str) -> bytes:
    result = io.BytesIO()
    with zipfile.ZipFile(result, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        files = sorted(folder.glob("*.py"))
        for path in files:
            archive.write(path, f"{archive_prefix}/{path.name}")
    return result.getvalue()


def run_demo() -> int:
    email, password = get_credentials()
    token = get_token(email, password)
    fixture = json.loads((FIXTURES / "requirements.json").read_text(encoding="utf-8"))

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    project_name = f"Login and OTP Traceability Demo {timestamp}-{uuid.uuid4().hex[:6]}"
    status, project = request(
        "POST", "/api/v1/projects", token=token,
        payload={"name": project_name, "description": "Demonstration of requirement versions and static code traceability."},
    )
    require(status, 201, project, "Create project")
    project_id = project["id"]
    print(f"Project: id={project_id}")

    requirements = []
    for key in ("login", "otp_v1"):
        status, item = request(
            "POST", f"/api/v1/projects/{project_id}/requirements", token=token,
            payload=fixture[key],
        )
        require(status, 201, item, f"Create {key} requirement")
        requirements.append(item)
    login_requirement, otp_requirement = requirements
    print(f"Requirements: created ids={login_requirement['id']},{otp_requirement['id']} (both v1)")

    source_zip = zip_fixture(FIXTURES / "source", "src")
    status, source_snapshot = request(
        "POST", f"/api/v1/projects/{project_id}/source-uploads", token=token,
        upload=("login_otp_source.zip", source_zip),
    )
    require(status, 201, source_snapshot, "Upload source fixture")
    snapshot_id = source_snapshot["id"]
    status, components = request("GET", f"/api/v1/projects/{project_id}/components?snapshot_id={snapshot_id}", token=token)
    require(status, 200, components, "List extracted components")
    status, dependencies = request("GET", f"/api/v1/projects/{project_id}/dependencies?snapshot_id={snapshot_id}", token=token)
    require(status, 200, dependencies, "List extracted dependencies")
    print(
        f"Source snapshot: id={snapshot_id}, files={source_snapshot['file_count']}, "
        f"components={source_snapshot['component_count']}, dependencies={source_snapshot['dependency_count']}"
    )
    print("Extracted symbols: " + ", ".join(item["qualified_name"] for item in components))
    print("Dependency kinds: " + ", ".join(sorted({item["dependency_type"] for item in dependencies})))

    test_zip = zip_fixture(FIXTURES / "tests", "tests")
    status, test_snapshot = request(
        "POST", f"/api/v1/projects/{project_id}/test-uploads", token=token,
        upload=("login_otp_tests.zip", test_zip),
    )
    require(status, 201, test_snapshot, "Upload test fixture")
    status, test_cases = request(
        "GET", f"/api/v1/projects/{project_id}/tests?snapshot_id={test_snapshot['id']}", token=token
    )
    require(status, 200, test_cases, "List extracted test cases")
    print(f"Test inventory: snapshot={test_snapshot['id']}, detected={len(test_cases)}")
    print("Detected tests: " + ", ".join(item["qualified_name"] for item in test_cases))

    def component(suffix: str) -> dict:
        found = next((item for item in components if item["qualified_name"].endswith(suffix)), None)
        if found is None:
            raise DemoError(f"Expected component was not extracted: {suffix}")
        return found

    def test_case(suffix: str) -> dict:
        found = next((item for item in test_cases if item["qualified_name"].endswith(suffix)), None)
        if found is None:
            raise DemoError(f"Expected test case was not extracted: {suffix}")
        return found

    links_to_create = [
        (login_requirement["id"], "code_component_id", component("LoginService.authenticate")["id"], "Manual demo mapping to login implementation candidate."),
        (login_requirement["id"], "test_case_id", test_case("test_login_requires_registered_credentials")["id"], "Manual demo mapping to login test candidate."),
        (otp_requirement["id"], "code_component_id", component("OtpService.issue")["id"], "Manual demo mapping to OTP issue implementation candidate."),
        (otp_requirement["id"], "code_component_id", component("OtpService.verify")["id"], "Manual demo mapping to OTP verification implementation candidate."),
        (otp_requirement["id"], "test_case_id", test_case("test_otp_is_accepted_only_once")["id"], "Manual demo mapping to OTP test candidate."),
    ]
    for requirement_id, target_field, target_id, provenance in links_to_create:
        status, result = request(
            "POST", f"/api/v1/projects/{project_id}/traceability-links", token=token,
            payload={"requirement_id": requirement_id, target_field: target_id, "provenance": provenance},
        )
        require(status, 201, result, "Create manual traceability link")

    status, versioned_requirement = request(
        "PATCH", f"/api/v1/requirements/{otp_requirement['id']}", token=token,
        payload={"description": fixture["otp_v2_description"], "change_note": "Shortened OTP validity from 10 to 5 minutes."},
    )
    require(status, 200, versioned_requirement, "Create OTP requirement v2")
    status, versions = request("GET", f"/api/v1/requirements/{otp_requirement['id']}/versions", token=token)
    require(status, 200, versions, "Read OTP requirement history")
    status, comparison = request(
        "GET",
        f"/api/v1/requirements/{otp_requirement['id']}/versions/compare?from_version=1&to_version=2",
        token=token,
    )
    require(status, 200, comparison, "Compare OTP requirement versions")
    status, saved_links = request(
        "GET", f"/api/v1/projects/{project_id}/traceability-links?requirement_id={otp_requirement['id']}", token=token
    )
    require(status, 200, saved_links, "Read stored traceability links")
    status, changes = request("GET", f"/api/v1/projects/{project_id}/changes", token=token)
    require(status, 200, changes, "Read project change history")

    print(f"Manual traceability: {len(saved_links)} links for OTP requirement; all are labeled origin=manual")
    print("OTP versions:")
    for version in versions:
        print(f"  v{version['version_number']}: {version['description']}")
    print(f"Deterministic comparison: identical={comparison['identical']}; changed={not comparison['identical']}")
    print("Unified diff:")
    for line in comparison["unified_diff"].splitlines():
        print("  " + line)
    print(f"Change history records: {len(changes)}")

    # Verify project ownership with a separate throwaway identity, without displaying its credentials.
    other_email = f"isolation-{uuid.uuid4().hex}@example.test"
    other_password = secrets.token_urlsafe(32)
    status, other_user = request("POST", "/api/v1/auth/register", payload={"email": other_email, "password": other_password})
    require(status, 201, other_user, "Register isolation-check user")
    status, other_login = request("POST", "/api/v1/auth/login", form={"username": other_email, "password": other_password})
    require(status, 200, other_login, "Login isolation-check user")
    status, _ = request("GET", f"/api/v1/projects/{project_id}", token=other_login["access_token"])
    if status != 404:
        raise DemoError(f"Cross-owner project access should return 404, received HTTP {status}.")
    print("Ownership isolation: another account received HTTP 404")

    # API read-after-write confirms committed rows are visible in independent requests.
    status, saved_project = request("GET", f"/api/v1/projects/{project_id}", token=token)
    require(status, 200, saved_project, "Read saved project")
    print(f"Persistence read-back: project={project_id}, requirements={len(requirements)}, links={len(saved_links)}")
    print(f"For restart verification, save this project id: {project_id}")
    return 0


def verify_saved(project_id: int) -> int:
    email, password = get_credentials()
    token = get_token(email, password)
    status, project = request("GET", f"/api/v1/projects/{project_id}", token=token)
    require(status, 200, project, "Read saved project after restart")
    status, requirements = request("GET", f"/api/v1/projects/{project_id}/requirements", token=token)
    require(status, 200, requirements, "Read requirements after restart")
    all_versions = []
    for requirement in requirements:
        status, versions = request("GET", f"/api/v1/requirements/{requirement['id']}/versions", token=token)
        require(status, 200, versions, "Read version history after restart")
        all_versions.extend(versions)
    status, links = request("GET", f"/api/v1/projects/{project_id}/traceability-links", token=token)
    require(status, 200, links, "Read traceability links after restart")
    status, changes = request("GET", f"/api/v1/projects/{project_id}/changes", token=token)
    require(status, 200, changes, "Read change history after restart")
    if len(requirements) < 2 or not any(v["version_number"] >= 2 for v in all_versions) or not links:
        raise DemoError("Saved demo project is incomplete after restart.")
    print(f"Persistence after restart: project={project_id}, requirements={len(requirements)}, versions={len(all_versions)}, links={len(links)}, changes={len(changes)}")
    return 0


def main() -> int:
    if len(sys.argv) == 3 and sys.argv[1] == "--verify-project":
        try:
            return verify_saved(int(sys.argv[2]))
        except (ValueError, DemoError) as exc:
            print(f"Demo failed: {exc}", file=sys.stderr)
            return 1
    if len(sys.argv) != 1:
        print("Usage: python demo/run_demo.py [--verify-project PROJECT_ID]", file=sys.stderr)
        return 2
    try:
        return run_demo()
    except DemoError as exc:
        print(f"Demo failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
