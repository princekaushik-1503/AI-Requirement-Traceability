"""Safe Python source/ZIP ingestion and persistence of AST-derived records."""

from __future__ import annotations

import hashlib
import json

from sqlalchemy.orm import Session

from ..code_parser import SourceParseError, classify_test_components, parse_python_files
from ..config import Settings
from ..models import (
    CodeComponent,
    ExtractedDependency,
    Project,
    SourceSnapshot,
    TestCase,
    UploadedSourceFile,
)
from ..upload_validation import UploadValidationError, _safe_upload_name, validate_and_read_python_files


def create_snapshot(
    db: Session,
    *,
    project: Project,
    user_id: int,
    filename: str,
    payload: bytes,
    kind: str,
    settings: Settings,
) -> dict:
    files = validate_and_read_python_files(filename, payload, settings)
    parsed_files = parse_python_files({item.relative_path: item.source_text for item in files})
    snapshot = SourceSnapshot(
        project_id=project.id,
        uploaded_by=user_id,
        original_filename=_safe_upload_name(filename),
        kind=kind,
        sha256=hashlib.sha256(payload).hexdigest(),
    )
    db.add(snapshot)
    db.flush()
    persisted_files: dict[str, UploadedSourceFile] = {}
    for item in files:
        row = UploadedSourceFile(
            snapshot_id=snapshot.id,
            relative_path=item.relative_path,
            sha256=hashlib.sha256(item.source_text.encode("utf-8")).hexdigest(),
            source_text=item.source_text,
        )
        db.add(row)
        persisted_files[item.relative_path] = row
    db.flush()

    components: list[CodeComponent] = []
    component_map: dict[tuple[str, str], CodeComponent] = {}
    for file_result in parsed_files:
        source_file = persisted_files[file_result.path]
        for item in file_result.components:
            component = CodeComponent(
                snapshot_id=snapshot.id,
                source_file_id=source_file.id,
                component_key=f"{file_result.path}::{item.qualified_name}::{item.component_type}:{item.line_number}",
                component_type=item.component_type,
                name=item.name,
                qualified_name=item.qualified_name,
                parent_class=item.parent_class,
                arguments_json=json.dumps(item.arguments, ensure_ascii=False),
                line_number=item.line_number,
                end_line_number=item.end_line_number,
            )
            db.add(component)
            components.append(component)
            component_map[(file_result.path, item.qualified_name)] = component
    db.flush()

    definitions_by_qualified: dict[str, list[CodeComponent]] = {}
    definitions_by_name: dict[str, list[CodeComponent]] = {}
    for component in components:
        if component.component_type != "module":
            definitions_by_qualified.setdefault(component.qualified_name, []).append(component)
            definitions_by_name.setdefault(component.name, []).append(component)

    dependency_count = 0
    for file_result in parsed_files:
        source_file = persisted_files[file_result.path]
        for dependency in file_result.dependencies:
            source_component = component_map.get((file_result.path, dependency.source_qualified_name))
            target = _resolve_dependency(dependency.dependency_type, dependency.target_name,
                                         definitions_by_qualified, definitions_by_name)
            db.add(
                ExtractedDependency(
                    snapshot_id=snapshot.id,
                    source_file_id=source_file.id,
                    source_component_id=source_component.id if source_component else None,
                    target_component_id=target.id if target else None,
                    dependency_type=dependency.dependency_type,
                    target_name=dependency.target_name,
                    line_number=dependency.line_number,
                )
            )
            dependency_count += 1

    test_count = 0
    if kind == "tests":
        for file_result, component in classify_test_components(parsed_files):
            db.add(
                TestCase(
                    project_id=project.id,
                    snapshot_id=snapshot.id,
                    source_file_id=persisted_files[file_result.path].id,
                    name=component.name,
                    qualified_name=component.qualified_name,
                    framework=component.test_framework or "pytest",
                    line_number=component.line_number,
                    end_line_number=component.end_line_number,
                )
            )
            test_count += 1
    db.flush()
    return {
        "snapshot": snapshot,
        "file_count": len(files),
        "component_count": len(components),
        "dependency_count": dependency_count,
        "test_case_count": test_count,
    }


def _resolve_dependency(kind, target_name, by_qualified, by_name):
    if kind == "calls":
        if "." not in target_name:
            matches = by_name.get(target_name, [])
        else:
            matches = by_qualified.get(target_name, [])
            if not matches:
                matches = [item for name, values in by_qualified.items() if name.endswith("." + target_name) for item in values]
    elif kind == "inherits":
        matches = by_qualified.get(target_name, [])
        if not matches:
            matches = by_name.get(target_name.split(".")[-1], [])
    else:
        target = target_name.lstrip(".")
        matches = by_qualified.get(target, [])
    return matches[0] if len(matches) == 1 else None
