"""Dependency-free tests for authentication primitives and static source extraction."""

import unittest
import io
import zipfile

from app.code_parser import SourceParseError, classify_test_components, parse_python_files
from app.config import Settings, validate_settings
from app.security import TokenError, create_access_token, decode_access_token, hash_password, verify_password
from app.upload_validation import UploadValidationError, validate_and_read_python_files


class SecurityTests(unittest.TestCase):
    def test_password_hash_verifies_and_is_salted(self):
        one = hash_password("correct horse battery staple")
        two = hash_password("correct horse battery staple")
        self.assertNotEqual(one, two)
        self.assertTrue(verify_password("correct horse battery staple", one))
        self.assertFalse(verify_password("wrong password", one))

    def test_hs256_token_round_trip_and_signature_validation(self):
        secret = "local-test-secret-that-is-longer-than-32-bytes"
        token = create_access_token(73, secret, 10)
        self.assertEqual(decode_access_token(token, secret), 73)
        with self.assertRaises(TokenError):
            decode_access_token(token + "x", secret)


class ASTExtractionTests(unittest.TestCase):
    def test_extracts_module_classes_async_functions_methods_and_arguments(self):
        files = {
            "pkg/service.py": """import os
from pkg.models import Base

class Store(Base):
    def save(self, item, *, commit=True):
        self.finish(item)
        return persist(item)

    def finish(self, item):
        return item

async def fetch(key, *args, **kwargs):
    return key
"""
        }
        (parsed,) = parse_python_files(files)
        by_type_name = {(item.component_type, item.name): item for item in parsed.components}
        self.assertIn(("module", "service"), by_type_name)
        self.assertIn(("class", "Store"), by_type_name)
        self.assertIn(("method", "save"), by_type_name)
        self.assertIn(("async_function", "fetch"), by_type_name)
        self.assertEqual(by_type_name[("method", "save")].arguments, ["self", "item", "*", "commit"])
        self.assertEqual(by_type_name[("async_function", "fetch")].arguments, ["key", "*args", "**kwargs"])
        dependency_pairs = {(item.dependency_type, item.target_name) for item in parsed.dependencies}
        self.assertIn(("import", "os"), dependency_pairs)
        self.assertIn(("import", "pkg.models.Base"), dependency_pairs)
        self.assertIn(("inherits", "Base"), dependency_pairs)
        self.assertIn(("calls", "persist"), dependency_pairs)
        self.assertIn(("calls", "pkg.service.Store.finish"), dependency_pairs)

    def test_detects_pytest_and_unittest_test_functions(self):
        parsed = parse_python_files({
            "test_service.py": """import unittest

def test_top_level():
    pass

class TestStore(unittest.TestCase):
    def test_saves(self):
        pass
"""
        })
        tests = [(component.name, component.test_framework) for _, component in classify_test_components(parsed)]
        self.assertEqual(tests, [("test_top_level", "pytest"), ("test_saves", "unittest")])

    def test_syntax_errors_are_reported_without_execution(self):
        with self.assertRaisesRegex(SourceParseError, "invalid.py.*line 1"):
            parse_python_files({"invalid.py": "def broken(:\n    pass"})

    def test_relative_from_import_keeps_correct_module_name(self):
        (parsed,) = parse_python_files({"pkg/consumer.py": "from . import models\nfrom ..shared.types import Item\n"})
        imports = [item.target_name for item in parsed.dependencies if item.dependency_type == "import"]
        self.assertEqual(imports, [".models", "..shared.types.Item"])


class UploadValidationTests(unittest.TestCase):
    @staticmethod
    def settings(**overrides):
        values = {
            "database_url": "",
            "jwt_secret": "",
            "jwt_expiry_minutes": 60,
            "cors_origins": ("http://localhost:3000",),
            "max_python_file_bytes": 1024,
            "max_zip_bytes": 4096,
            "max_zip_unpacked_bytes": 2048,
            "max_zip_files": 10,
        }
        values.update(overrides)
        return Settings(**values)

    def test_python_file_and_zip_validation(self):
        source = validate_and_read_python_files("folder\\service.py", b"def run(): pass\n", self.settings())
        self.assertEqual(source[0].relative_path, "service.py")
        self.assertEqual(source[0].source_text, "def run(): pass\n")
        archive_bytes = io.BytesIO()
        with zipfile.ZipFile(archive_bytes, "w") as archive:
            archive.writestr("pkg/service.py", "class Service: pass\n")
            archive.writestr("README.txt", "ignored safely")
        zipped = validate_and_read_python_files("project.zip", archive_bytes.getvalue(), self.settings())
        self.assertEqual([(item.relative_path, item.source_text) for item in zipped],
                         [("pkg/service.py", "class Service: pass\n")])

    def test_rejects_unsupported_invalid_and_traversal_uploads(self):
        with self.assertRaises(UploadValidationError):
            validate_and_read_python_files("source.csv", b"x", self.settings())
        with self.assertRaises(UploadValidationError):
            validate_and_read_python_files("source.py", b"\xff", self.settings())
        with self.assertRaises(UploadValidationError):
            validate_and_read_python_files("broken.zip", b"not a zip", self.settings())
        archive_bytes = io.BytesIO()
        with zipfile.ZipFile(archive_bytes, "w") as archive:
            archive.writestr("../escape.py", "pass\n")
        with self.assertRaisesRegex(UploadValidationError, "path traversal"):
            validate_and_read_python_files("project.zip", archive_bytes.getvalue(), self.settings())

    def test_enforces_file_archive_entry_and_unpacked_limits(self):
        with self.assertRaises(UploadValidationError):
            validate_and_read_python_files("large.py", b"x" * 1025, self.settings())
        archive_bytes = io.BytesIO()
        with zipfile.ZipFile(archive_bytes, "w") as archive:
            archive.writestr("large.py", "x" * 1025)
        with self.assertRaisesRegex(UploadValidationError, "per-file"):
            validate_and_read_python_files("project.zip", archive_bytes.getvalue(), self.settings())


class ConfigurationTests(unittest.TestCase):
    def test_rejects_sqlite_and_short_jwt_secret(self):
        base = {
            "database_url": "sqlite:///not-allowed.db",
            "jwt_secret": "01234567890123456789012345678901",
            "jwt_expiry_minutes": 60,
            "cors_origins": ("http://localhost:3000",),
            "max_python_file_bytes": 1024,
            "max_zip_bytes": 2048,
            "max_zip_unpacked_bytes": 4096,
            "max_zip_files": 10,
        }
        with self.assertRaisesRegex(RuntimeError, "SQLite is not supported"):
            validate_settings(Settings(**base))
        base["database_url"] = "postgresql+psycopg://user:pass@localhost:5432/app"
        base["jwt_secret"] = "short"
        with self.assertRaisesRegex(RuntimeError, "at least 32 bytes"):
            validate_settings(Settings(**base))


if __name__ == "__main__":
    unittest.main()
