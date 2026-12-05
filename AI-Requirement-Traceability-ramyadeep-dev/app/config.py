"""Environment-based configuration for the separate traceability API."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


APP_DIR = Path(__file__).resolve().parent
BACKEND_DIR = APP_DIR.parent

try:
    from dotenv import load_dotenv

    load_dotenv(BACKEND_DIR / ".env", override=False)
except ImportError:  # Environment variables can still be supplied by the process/container.
    pass


@dataclass(frozen=True)
class Settings:
    database_url: str
    jwt_secret: str
    jwt_expiry_minutes: int
    cors_origins: tuple[str, ...]
    max_python_file_bytes: int
    max_zip_bytes: int
    max_zip_unpacked_bytes: int
    max_zip_files: int


def get_settings() -> Settings:
    """Load settings; the PostgreSQL URL and a strong JWT secret are required at runtime."""

    origins = tuple(
        origin.strip()
        for origin in os.getenv("TRACEABILITY_CORS_ORIGINS", "http://localhost:3000").split(",")
        if origin.strip()
    )
    return Settings(
        database_url=os.getenv("TRACEABILITY_DATABASE_URL", "").strip(),
        jwt_secret=os.getenv("TRACEABILITY_JWT_SECRET", ""),
        jwt_expiry_minutes=int(os.getenv("TRACEABILITY_JWT_EXPIRY_MINUTES", "60")),
        cors_origins=origins,
        max_python_file_bytes=int(os.getenv("TRACEABILITY_MAX_PYTHON_FILE_BYTES", str(2 * 1024 * 1024))),
        max_zip_bytes=int(os.getenv("TRACEABILITY_MAX_ZIP_BYTES", str(10 * 1024 * 1024))),
        max_zip_unpacked_bytes=int(os.getenv("TRACEABILITY_MAX_ZIP_UNPACKED_BYTES", str(25 * 1024 * 1024))),
        max_zip_files=int(os.getenv("TRACEABILITY_MAX_ZIP_FILES", "250")),
    )


def validate_settings(settings: Settings) -> None:
    if not settings.database_url:
        raise RuntimeError("TRACEABILITY_DATABASE_URL is required and must point to PostgreSQL.")
    if not settings.database_url.startswith("postgresql+psycopg://"):
        raise RuntimeError("TRACEABILITY_DATABASE_URL must use postgresql+psycopg; SQLite is not supported here.")
    if len(settings.jwt_secret.encode("utf-8")) < 32:
        raise RuntimeError("TRACEABILITY_JWT_SECRET must contain at least 32 bytes.")
    if not 1 <= settings.jwt_expiry_minutes <= 24 * 60:
        raise RuntimeError("TRACEABILITY_JWT_EXPIRY_MINUTES must be between 1 and 1440.")
    if not settings.cors_origins:
        raise RuntimeError("Configure at least one origin in TRACEABILITY_CORS_ORIGINS.")
    if "*" in settings.cors_origins:
        raise RuntimeError("Use explicit origins in TRACEABILITY_CORS_ORIGINS; wildcard credentialed CORS is not allowed.")
    if min(settings.max_python_file_bytes, settings.max_zip_bytes, settings.max_zip_unpacked_bytes, settings.max_zip_files) < 1:
        raise RuntimeError("Upload limits must be positive integers.")
