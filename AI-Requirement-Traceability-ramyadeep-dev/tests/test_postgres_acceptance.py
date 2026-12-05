"""PostgreSQL-backed API acceptance test; requires a dedicated *_test database URL."""

from __future__ import annotations

import io
import os
import unittest
import uuid
import zipfile
from pathlib import Path
from urllib.parse import urlparse


TEST_DATABASE_URL = os.getenv("TRACEABILITY_TEST_DATABASE_URL", "").strip()
if not TEST_DATABASE_URL:
    raise unittest.SkipTest("Set TRACEABILITY_TEST_DATABASE_URL to an isolated PostgreSQL database ending in _test.")
parsed_url = urlparse(TEST_DATABASE_URL.replace("postgresql+psycopg://", "postgresql://", 1))
if not parsed_url.path.rstrip("/").endswith("_test"):
    raise unittest.SkipTest("Refusing to run acceptance tests unless the database name ends in _test.")

os.environ["TRACEABILITY_DATABASE_URL"] = TEST_DATABASE_URL
os.environ.setdefault("TRACEABILITY_JWT_SECRET", "test-only-random-secret-of-more-than-32-bytes")

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.database import get_engine  # noqa: E402
from app import models  # noqa: F401,E402
from app.main import app  # noqa: E402
from app.models import Project, Requirement, RequirementVersion, TraceabilityLink  # noqa: E402


class PostgreSQLAcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        migration_config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
        migration_config.set_main_option(
            "script_location", str(Path(__file__).resolve().parents[1] / "migrations")
        )
        command.upgrade(migration_config, "head")
        cls.engine = get_engine()
        cls.client_context = TestClient(app)
        cls.client = cls.client_context.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client_context.__exit__(None, None, None)

    def test_full_backend_workflow_and_persistence(self):
        suffix = uuid.uuid4().hex[:10]
        email = f"ramyadeep-{suffix}@example.test"
        password = "demo-only-passphrase-42"
        register = self.client.post("/api/v1/auth/register", json={"email": email, "password": password})
        self.assertEqual(register.status_code, 201, register.text)
        self.assertNotIn("password_hash", register.json())
        token_result = self.client.post("/api/v1/auth/login", data={"username": email, "password": password})
        self.assertEqual(token_result.status_code, 200, token_result.text)
        headers = {"Authorization": f"Bearer {token_result.json()['access_token']}"}
        self.assertEqual(self.client.get("/api/v1/auth/me", headers=headers).status_code, 200)

        project_response = self.client.post("/api/v1/projects", headers=headers,
                                            json={"name": f"Acceptance {suffix}", "description": "Dedicated backend API test"})
        self.assertEqual(project_response.status_code, 201, project_response.text)
        project_id = project_response.json()["id"]
        req_response = self.client.post(f"/api/v1/projects/{project_id}/requirements", headers=headers,
                                        json={"title": "Persist inventory", "description": "The system shall list source modules.", "priority": "high"})
        self.assertEqual(req_response.status_code, 201, req_response.text)
        requirement_id = req_response.json()["id"]

        source_zip = io.BytesIO()
        with zipfile.ZipFile(source_zip, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("pkg/models.py", "class Base:\n    pass\n")
            archive.writestr("pkg/service.py", """from pkg.models import Base

def helper(value):
    return value

class Service(Base):
    def run(self, value):
        return helper(value)

async def fetch(key):
    return key
""")
        upload = self.client.post(f"/api/v1/projects/{project_id}/source-uploads", headers=headers,
                                  files={"file": ("src.zip", source_zip.getvalue(), "application/zip")})
        self.assertEqual(upload.status_code, 201, upload.text)
        snapshot = upload.json()
        self.assertEqual(snapshot["file_count"], 2)
        self.assertGreater(snapshot["component_count"], 4)
        components_response = self.client.get(f"/api/v1/projects/{project_id}/components?snapshot_id={snapshot['id']}", headers=headers)
        self.assertEqual(components_response.status_code, 200)
        components = components_response.json()
        self.assertIn("pkg.service.Service.run", [item["qualified_name"] for item in components])
        dependencies = self.client.get(f"/api/v1/projects/{project_id}/dependencies?snapshot_id={snapshot['id']}", headers=headers).json()
        self.assertIn("import", [item["dependency_type"] for item in dependencies])
        self.assertIn("inherits", [item["dependency_type"] for item in dependencies])
        self.assertIn("calls", [item["dependency_type"] for item in dependencies])
        self.assertTrue(any(item["target_component_id"] is not None for item in dependencies))

        test_source = b"import unittest\n\ndef test_top_level():\n    assert True\n\nclass TestService(unittest.TestCase):\n    def test_run(self):\n        self.assertTrue(True)\n"
        test_upload = self.client.post(f"/api/v1/projects/{project_id}/test-uploads", headers=headers,
                                       files={"file": ("test_service.py", test_source, "text/x-python")})
        self.assertEqual(test_upload.status_code, 201, test_upload.text)
        test_cases = self.client.get(f"/api/v1/projects/{project_id}/tests?snapshot_id={test_upload.json()['id']}", headers=headers).json()
        self.assertEqual({item["framework"] for item in test_cases}, {"pytest", "unittest"})

        component = next(item for item in components if item["qualified_name"] == "pkg.service.Service.run")
        link_response = self.client.post(f"/api/v1/projects/{project_id}/traceability-links", headers=headers,
                                         json={"requirement_id": requirement_id, "code_component_id": component["id"], "provenance": "Manually linked during review"})
        self.assertEqual(link_response.status_code, 201, link_response.text)
        version_response = self.client.patch(f"/api/v1/requirements/{requirement_id}", headers=headers,
                                             json={"description": "The system shall list Python modules and methods.", "change_note": "Clarified extraction scope."})
        self.assertEqual(version_response.status_code, 200, version_response.text)
        versions = self.client.get(f"/api/v1/requirements/{requirement_id}/versions", headers=headers).json()
        self.assertEqual([item["version_number"] for item in versions], [1, 2])
        compare = self.client.get(f"/api/v1/requirements/{requirement_id}/versions/compare?from_version=1&to_version=2", headers=headers)
        self.assertEqual(compare.status_code, 200)
        self.assertFalse(compare.json()["identical"])
        stored_links = self.client.get(f"/api/v1/projects/{project_id}/traceability-links?requirement_id={requirement_id}", headers=headers).json()
        self.assertEqual(len(stored_links), 1)
        self.assertEqual(stored_links[0]["origin"], "manual")

        # A new ORM session models a process restart/reconnect and proves persisted records remain readable.
        with Session(self.engine) as session:
            self.assertIsNotNone(session.get(Project, project_id))
            self.assertEqual(session.query(RequirementVersion).filter_by(requirement_id=requirement_id).count(), 2)
            self.assertEqual(session.query(TraceabilityLink).filter_by(project_id=project_id).count(), 1)

        other_email = f"other-{suffix}@example.test"
        self.client.post("/api/v1/auth/register", json={"email": other_email, "password": password})
        other_login = self.client.post("/api/v1/auth/login", data={"username": other_email, "password": password}).json()
        denied = self.client.get(f"/api/v1/projects/{project_id}", headers={"Authorization": f"Bearer {other_login['access_token']}"})
        self.assertEqual(denied.status_code, 404)

        traversal_zip = io.BytesIO()
        with zipfile.ZipFile(traversal_zip, "w") as archive:
            archive.writestr("../outside.py", "print('not executed')")
        rejected = self.client.post(f"/api/v1/projects/{project_id}/source-uploads", headers=headers,
                                    files={"file": ("bad.zip", traversal_zip.getvalue(), "application/zip")})
        self.assertEqual(rejected.status_code, 422)


if __name__ == "__main__":
    unittest.main()
