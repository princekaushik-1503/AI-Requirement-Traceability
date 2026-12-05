"""Dependency-free validation for individual Python files and source ZIPs."""

from __future__ import annotations

import stat
import zipfile
from dataclasses import dataclass
from io import BytesIO
from pathlib import PurePosixPath

from .config import Settings


class UploadValidationError(ValueError):
    pass


@dataclass(frozen=True)
class SourceFilePayload:
    relative_path: str
    source_text: str


def validate_and_read_python_files(
    filename: str,
    payload: bytes,
    settings: Settings,
) -> list[SourceFilePayload]:
    safe_name = _safe_upload_name(filename)
    if safe_name.lower().endswith(".py"):
        if len(payload) > settings.max_python_file_bytes:
            raise UploadValidationError("Python source file exceeds the configured 2 MiB limit.")
        sources = [(safe_name, payload)]
    elif safe_name.lower().endswith(".zip"):
        if len(payload) > settings.max_zip_bytes:
            raise UploadValidationError("ZIP upload exceeds the configured 10 MiB limit.")
        sources = _read_zip(payload, settings)
    else:
        raise UploadValidationError("Upload a .py file or a .zip archive containing Python files.")
    if not sources:
        raise UploadValidationError("The upload contains no Python source files.")
    result = []
    total_unpacked = 0
    for path, data in sources:
        total_unpacked += len(data)
        if total_unpacked > settings.max_zip_unpacked_bytes:
            raise UploadValidationError("Unpacked Python source exceeds the configured 25 MiB limit.")
        try:
            source = data.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise UploadValidationError(f"{path} is not valid UTF-8 Python source.") from exc
        result.append(SourceFilePayload(relative_path=path, source_text=source))
    return result


def _read_zip(payload: bytes, settings: Settings) -> list[tuple[str, bytes]]:
    try:
        archive = zipfile.ZipFile(BytesIO(payload))
    except (zipfile.BadZipFile, OSError) as exc:
        raise UploadValidationError("Upload is not a valid ZIP archive.") from exc
    with archive:
        entries = archive.infolist()
        if len(entries) > settings.max_zip_files:
            raise UploadValidationError(f"ZIP archive exceeds the {settings.max_zip_files}-entry limit.")
        result: list[tuple[str, bytes]] = []
        total = 0
        seen_paths: set[str] = set()
        for entry in entries:
            path = _safe_archive_path(entry.filename.rstrip("/")) if entry.filename.rstrip("/") else ""
            if entry.is_dir():
                continue
            path = _safe_archive_path(entry.filename)
            if path in seen_paths:
                raise UploadValidationError(f"ZIP archive contains duplicate path '{path}'.")
            seen_paths.add(path)
            mode = (entry.external_attr >> 16) & 0xFFFF
            if stat.S_ISLNK(mode):
                raise UploadValidationError("ZIP archives containing symbolic links are not supported.")
            if not path.lower().endswith(".py"):
                continue
            if entry.flag_bits & 0x1:
                raise UploadValidationError("Encrypted ZIP entries are not supported.")
            if entry.file_size > settings.max_python_file_bytes:
                raise UploadValidationError(f"ZIP entry '{path}' exceeds the per-file 2 MiB limit.")
            if entry.compress_size and entry.file_size / entry.compress_size > 100:
                raise UploadValidationError(f"ZIP entry '{path}' has an unsafe compression ratio.")
            total += entry.file_size
            if total > settings.max_zip_unpacked_bytes:
                raise UploadValidationError("ZIP archive exceeds the 25 MiB unpacked-source limit.")
            try:
                content = archive.read(entry)
            except (zipfile.BadZipFile, RuntimeError, OSError, NotImplementedError) as exc:
                raise UploadValidationError(f"Could not safely read ZIP entry '{path}'.") from exc
            result.append((path, content))
    return result


def _safe_upload_name(filename: str) -> str:
    if not filename or "\0" in filename:
        raise UploadValidationError("A valid upload filename is required.")
    normalized = filename.replace("\\", "/")
    name = normalized.rsplit("/", 1)[-1]
    if name in ("", ".", "..") or len(name) > 255:
        raise UploadValidationError("Upload filename is invalid.")
    return name


def _safe_archive_path(path: str) -> str:
    if not path or "\0" in path or "\\" in path or ":" in path:
        raise UploadValidationError("ZIP archive contains an invalid or unsafe file path.")
    pure = PurePosixPath(path)
    if pure.is_absolute() or any(part in ("..", "") for part in pure.parts) or path.startswith("/"):
        raise UploadValidationError("ZIP archive path traversal is not allowed.")
    normalized = pure.as_posix()
    if len(normalized) > 500:
        raise UploadValidationError("ZIP entry path is too long.")
    return normalized
