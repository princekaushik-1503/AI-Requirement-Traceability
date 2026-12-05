"""Project management endpoints, scoped to the authenticated owner."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_user
from ..models import Project, SourceSnapshot, User, ChangeRecord
from ..schemas import ChangeRecordRead, ProjectCreate, ProjectRead, ProjectUpdate, SourceSnapshotRead
from .common import add_change, owned_project


router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Project:
    project = Project(owner_id=user.id, name=payload.name.strip(), description=payload.description)
    if not project.name:
        raise HTTPException(status_code=422, detail="Project name cannot be blank.")
    db.add(project)
    try:
        db.flush()
        add_change(
            db,
            project_id=project.id,
            actor_id=user.id,
            entity_type="project",
            entity_id=project.id,
            action="created",
            summary=f"Project '{project.name}' created.",
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="A project with this name already exists for this user.") from exc
    db.refresh(project)
    return project


@router.get("", response_model=list[ProjectRead])
def list_projects(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[Project]:
    return db.query(Project).filter_by(owner_id=user.id).order_by(Project.created_at.desc(), Project.id.desc()).all()


@router.get("/{project_id}", response_model=ProjectRead)
def get_project(project_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Project:
    return owned_project(db, project_id, user.id)


@router.patch("/{project_id}", response_model=ProjectRead)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Project:
    project = owned_project(db, project_id, user.id)
    changes = {key: value for key, value in payload.model_dump(exclude_unset=True).items() if value is not None}
    if "name" in changes:
        changes["name"] = changes["name"].strip()
        if not changes["name"]:
            raise HTTPException(status_code=422, detail="Project name cannot be blank.")
    for key, value in changes.items():
        setattr(project, key, value)
    add_change(db, project_id=project.id, actor_id=user.id, entity_type="project", entity_id=project.id,
               action="updated", summary=f"Project '{project.name}' updated.")
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="A project with this name already exists for this user.") from exc
    db.refresh(project)
    return project


@router.get("/{project_id}/files", response_model=list[SourceSnapshotRead])
def project_files(project_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict]:
    owned_project(db, project_id, user.id)
    snapshots = db.query(SourceSnapshot).filter_by(project_id=project_id).order_by(SourceSnapshot.created_at.desc(), SourceSnapshot.id.desc()).all()
    return [
        {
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
        for snapshot in snapshots
    ]


@router.get("/{project_id}/changes", response_model=list[ChangeRecordRead])
def project_changes(project_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[ChangeRecord]:
    owned_project(db, project_id, user.id)
    return db.query(ChangeRecord).filter_by(project_id=project_id).order_by(ChangeRecord.id.desc()).limit(500).all()
