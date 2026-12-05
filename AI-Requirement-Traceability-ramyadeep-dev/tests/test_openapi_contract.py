"""Checks the committed OpenAPI snapshot required by frontend/AI integrators."""

import json
import unittest
from pathlib import Path


SPEC_PATH = Path(__file__).resolve().parents[1] / "openapi.json"


class OpenAPIContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.document = json.loads(SPEC_PATH.read_text(encoding="utf-8"))

    def test_auth_project_requirement_upload_trace_and_health_routes_are_documented(self):
        paths = self.document["paths"]
        expected = {
            ("post", "/api/v1/auth/register"),
            ("post", "/api/v1/auth/login"),
            ("get", "/api/v1/auth/me"),
            ("post", "/api/v1/projects"),
            ("get", "/api/v1/projects"),
            ("post", "/api/v1/projects/{project_id}/requirements"),
            ("patch", "/api/v1/requirements/{requirement_id}"),
            ("post", "/api/v1/projects/{project_id}/source-uploads"),
            ("post", "/api/v1/projects/{project_id}/test-uploads"),
            ("post", "/api/v1/projects/{project_id}/traceability-links"),
            ("get", "/health"),
        }
        actual = {(method.lower(), path) for path, methods in paths.items() for method in methods}
        self.assertTrue(expected.issubset(actual), expected - actual)

    def test_bearer_auth_and_structured_validation_errors_are_documented(self):
        security = self.document["components"]["securitySchemes"]
        self.assertEqual(security["OAuth2PasswordBearer"]["type"], "oauth2")
        operation = self.document["paths"]["/api/v1/projects"]["post"]
        self.assertTrue(operation["security"])
        error_schema = operation["responses"]["422"]["content"]["application/json"]["schema"]
        self.assertEqual(error_schema["$ref"], "#/components/schemas/APIError")
        self.assertIn("APIErrorDetail", self.document["components"]["schemas"])


if __name__ == "__main__":
    unittest.main()
