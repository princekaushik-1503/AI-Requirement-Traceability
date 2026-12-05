"""Python and ZIP uploads, AST component/dependency reads, and test-case inventory."""

import json
import logging

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..code_parser import SourceParseError
from ..config import get_settings
from ..database import get_db
from ..dependencies import get_current_user
from ..models import CodeComponent, ExtractedDependency, Project, SourceSnapshot, TestCase, UploadedSourceFile, User
from ..schemas import CodeComponentRead, DependencyRead, SourceSnapshotRead, TestCaseRead, UploadedFileRead
from ..services.source_ingest import UploadValidationError, create_snapshot
from .common import add_change, owned_project


logger = logging.getLogger(__name__)
router = APIRouter(tags=["source and tests"])


@router.post("/projects/{project_id}/source-uploads", response_model=SourceSnapshotRead, status_code=status.HTTP_201_CREATED)
async def upload_source(
    project_id: int,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return await _upload_snapshot(project_id, file, "source", user, db)


@router.post("/projects/{project_id}/test-uploads", response_model=SourceSnapshotRead, status_code=status.HTTP_201_CREATED)
async def upload_tests(
    project_id: int,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    return await _upload_snapshot(project_id, file, "tests", user, db)


async def _upload_snapshot(project_id: int, file: UploadFile, kind: str, user: User, db: Session) -> dict:
    try:
        project = owned_project(db, project_id, user.id)
        filename = file.filename or ""
        settings = get_settings()
        max_bytes = settings.max_zip_bytes if filename.lower().endswith(".zip") else settings.max_python_file_bytes
        payload = await file.read(max_bytes + 1)
        if len(payload) > max_bytes:
            raise HTTPException(status_code=413, detail=f"Upload exceeds the configured {max_bytes // (1024 * 1024)} MiB limit.")
        try:
            result = create_snapshot(
                db,
                project=project,
                user_id=user.id,
                filename=filename,
                payload=payload,
                kind=kind,
                settings=settings,
            )
        except (UploadValidationError, SourceParseError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        snapshot = result["snapshot"]
        add_change(
            db,
            project_id=project.id,
            actor_id=user.id,
            entity_type="source_snapshot",
            entity_id=snapshot.id,
            action="uploaded",
            summary=(f"Uploaded {kind} snapshot '{snapshot.original_filename}': "
                     f"{result['file_count']} files, {result['component_count']} components."),
        )
        db.commit()
        db.refresh(snapshot)
        return {
            "id": snapshot.id,
            "project_id": snapshot.project_id,
            "original_filename": snapshot.original_filename,
            "kind": snapshot.kind,
            "sha256": snapshot.sha256,
            "created_at": snapshot.created_at,
            "file_count": result["file_count"],
            "component_count": result["component_count"],
            "dependency_count": result["dependency_count"],
            "test_case_count": result["test_case_count"],
        }
    except HTTPException:
        db.rollback()
        raise
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Database error while saving source snapshot")
        raise HTTPException(status_code=500, detail="Could not save the source snapshot.") from exc
    finally:
        await file.close()


@router.get("/projects/{project_id}/components", response_model=list[CodeComponentRead])
def list_components(
    project_id: int,
    snapshot_id: int | None = Query(default=None, ge=1),
    limit: int = Query(default=500, ge=1, le=2000),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    owned_project(db, project_id, user.id)
    query = db.query(CodeComponent).join(SourceSnapshot).filter(SourceSnapshot.project_id == project_id)
    if snapshot_id is not None:
        query = query.filter(CodeComponent.snapshot_id == snapshot_id)
    components = query.order_by(CodeComponent.id).offset(offset).limit(limit).all()
    return [
        {
            "id": item.id,
            "snapshot_id": item.snapshot_id,
            "source_file_id": item.source_file_id,
            "component_key": item.component_key,
            "component_type": item.component_type,
            "name": item.name,
            "qualified_name": item.qualified_name,
            "parent_class": item.parent_class,
            "arguments": json.loads(item.arguments_json),
            "line_number": item.line_number,
            "end_line_number": item.end_line_number,
        }
        for item in components
    ]


@router.get("/projects/{project_id}/dependencies", response_model=list[DependencyRead])
def list_dependencies(
    project_id: int,
    snapshot_id: int | None = Query(default=None, ge=1),
    limit: int = Query(default=1000, ge=1, le=5000),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ExtractedDependency]:
    owned_project(db, project_id, user.id)
    query = db.query(ExtractedDependency).join(SourceSnapshot).filter(SourceSnapshot.project_id == project_id)
    if snapshot_id is not None:
        query = query.filter(ExtractedDependency.snapshot_id == snapshot_id)
    return query.order_by(ExtractedDependency.id).offset(offset).limit(limit).all()


@router.get("/projects/{project_id}/tests", response_model=list[TestCaseRead])
def list_test_cases(
    project_id: int,
    snapshot_id: int | None = Query(default=None, ge=1),
    limit: int = Query(default=500, ge=1, le=2000),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TestCase]:
    owned_project(db, project_id, user.id)
    query = db.query(TestCase).filter_by(project_id=project_id)
    if snapshot_id is not None:
        query = query.filter(TestCase.snapshot_id == snapshot_id)
    return query.order_by(TestCase.id).offset(offset).limit(limit).all()


@router.get("/test-cases/{test_case_id}", response_model=TestCaseRead)
def get_test_case(
    test_case_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TestCase:
    test_case = (
        db.query(TestCase)
        .join(Project, TestCase.project_id == Project.id)
        .filter(TestCase.id == test_case_id, Project.owner_id == user.id)
        .first()
    )
    if test_case is None:
        raise HTTPException(status_code=404, detail="Test case was not found.")
    return test_case


@router.get("/source-snapshots/{snapshot_id}", response_model=SourceSnapshotRead)
def get_snapshot(
    snapshot_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    snapshot = _owned_snapshot(db, snapshot_id, user.id)
    return {
        "id": snapshot.id,
        "project_id": snapshot.project_id,
        "original_filename": snapshot.original_filename,
        "kind": snapshot.kind,
        "sha256": snapshot.sha256,
        "created_at": snapshot.created_at,
        "file_count": len(snapshot.files),
        "component_count": len(snapshot.components),
        "dependency_count": len(snapshot.dependencies),
        "test_case_count": len(snapshot.test_cases),
    }


@router.get("/source-snapshots/{snapshot_id}/files", response_model=list[UploadedFileRead])
def list_snapshot_files(
    snapshot_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[UploadedSourceFile]:
    snapshot = _owned_snapshot(db, snapshot_id, user.id)
    return db.query(UploadedSourceFile).filter_by(snapshot_id=snapshot.id).order_by(UploadedSourceFile.relative_path).all()


@router.get("/source-snapshots/{snapshot_id}/files/{file_id}")
def get_snapshot_file(
    snapshot_id: int,
    file_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    snapshot = _owned_snapshot(db, snapshot_id, user.id)
    item = db.query(UploadedSourceFile).filter_by(id=file_id, snapshot_id=snapshot.id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Source file was not found.")
    return {"id": item.id, "snapshot_id": snapshot.id, "relative_path": item.relative_path,
            "sha256": item.sha256, "source_text": item.source_text}


def _owned_snapshot(db: Session, snapshot_id: int, user_id: int) -> SourceSnapshot:
    snapshot = (
        db.query(SourceSnapshot)
        .join(Project)
        .filter(SourceSnapshot.id == snapshot_id,
                Project.owner_id == user_id)
        .first()
    )
    if snapshot is None:
        raise HTTPException(status_code=404, detail="Source snapshot was not found.")
    return snapshot
