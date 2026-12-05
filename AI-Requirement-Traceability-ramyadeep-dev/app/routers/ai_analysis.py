"""AI-powered requirement drift and impact analysis endpoint."""

import ast
import sys
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_user
from ..models import (
    Project,
    Requirement,
    RequirementVersion,
    SourceSnapshot,
    TestCase,
    UploadedSourceFile,
    User,
)

router = APIRouter(tags=["AI Analysis"])

AI_ENGINE_PATH = Path(__file__).resolve().parents[3] / "ai-engine"
if str(AI_ENGINE_PATH) not in sys.path:
    sys.path.insert(0, str(AI_ENGINE_PATH))

from main import analyze_requirement_change  # noqa: E402


def _function_nodes(node):
    return [
        n for n in node.body
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]


def _describe_class(node):
    """Docstring plus method names/docstrings, so semantic matching has context."""
    parts = []
    doc = ast.get_docstring(node)
    if doc:
        parts.append(doc)
    for method in _function_nodes(node):
        if method.name.startswith("__"):
            continue
        text = method.name.replace("_", " ")
        method_doc = ast.get_docstring(method)
        parts.append(f"{text}. {method_doc}" if method_doc else text)
    return " ".join(parts)


def _collect_components(db: Session, project_id: int) -> dict:
    """Top-level classes/functions of the latest uploaded version of each source file."""
    rows = (
        db.query(UploadedSourceFile)
        .join(SourceSnapshot, UploadedSourceFile.snapshot_id == SourceSnapshot.id)
        .filter(
            SourceSnapshot.project_id == project_id,
            SourceSnapshot.kind == "source",
        )
        .order_by(SourceSnapshot.id)
        .all()
    )
    latest_by_path = {row.relative_path: row for row in rows}

    components = {}
    for path, row in latest_by_path.items():
        try:
            tree = ast.parse(row.source_text)
        except SyntaxError:
            continue
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                name, description = node.name, _describe_class(node)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = node.name
                description = ast.get_docstring(node) or node.name.replace("_", " ")
            else:
                continue
            if name in components:
                name = f"{name} ({path})"
            components[name] = description
    return components


def _collect_tests(db: Session, project_id: int) -> dict:
    """Test cases from uploaded test files, described by docstring or readable name."""
    cases = (
        db.query(TestCase)
        .filter(TestCase.project_id == project_id)
        .order_by(TestCase.id)
        .all()
    )
    latest = {case.qualified_name: case for case in cases}

    source_cache = {}
    tests = {}
    for qualified_name, case in latest.items():
        description = case.name.replace("_", " ")
        if case.source_file_id not in source_cache:
            source_file = db.get(UploadedSourceFile, case.source_file_id)
            source_cache[case.source_file_id] = source_file.source_text if source_file else ""
        try:
            tree = ast.parse(source_cache[case.source_file_id])
            for node in ast.walk(tree):
                if (
                    isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and node.name == case.name
                    and node.lineno == case.line_number
                ):
                    doc = ast.get_docstring(node)
                    if doc:
                        description = f"{description}. {doc}"
                    break
        except SyntaxError:
            pass
        tests[qualified_name] = description
    return tests


@router.get(
    "/requirements/{requirement_id}/ai-analysis",
    summary="Analyze requirement drift between two versions",
)
def analyze_requirement(
    requirement_id: int,
    from_version: int,
    to_version: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    requirement = (
        db.query(Requirement)
        .join(Project, Requirement.project_id == Project.id)
        .filter(
            Requirement.id == requirement_id,
            Project.owner_id == user.id,
        )
        .first()
    )

    if requirement is None:
        raise HTTPException(status_code=404, detail="Requirement not found.")

    versions = (
        db.query(RequirementVersion)
        .filter(
            RequirementVersion.requirement_id == requirement_id,
            RequirementVersion.version_number.in_([from_version, to_version]),
        )
        .all()
    )
    by_number = {v.version_number: v for v in versions}

    if from_version not in by_number or to_version not in by_number:
        raise HTTPException(status_code=404, detail="Requirement version not found.")

    old_text = by_number[from_version].description
    new_text = by_number[to_version].description

    # Use the project's uploaded code/tests; fall back to the engine's sample
    # data only when the project has nothing uploaded yet.
    components = _collect_components(db, requirement.project_id)
    tests = _collect_tests(db, requirement.project_id)
    data_source = "uploaded" if (components or tests) else "sample"

    try:
        if data_source == "uploaded":
            ai_result = analyze_requirement_change(
                old_text, new_text, code_components=components, test_cases=tests
            )
        else:
            ai_result = analyze_requirement_change(old_text, new_text)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"AI analysis failed: {type(exc).__name__}",
        ) from exc

    if data_source == "uploaded":
        note = "Impact analysis used the code components and tests uploaded to this project."
    else:
        note = "No code or tests uploaded for this project; impact analysis used the AI engine's built-in sample data."

    return {
        "requirement_id": requirement_id,
        "from_version": from_version,
        "to_version": to_version,
        "old_requirement": old_text,
        "new_requirement": new_text,
        "drift": ai_result["drift"],
        "impact": ai_result["impact"],
        "data_source": data_source,
        "components_analyzed": len(components),
        "tests_analyzed": len(tests),
        "note": note,
    }
