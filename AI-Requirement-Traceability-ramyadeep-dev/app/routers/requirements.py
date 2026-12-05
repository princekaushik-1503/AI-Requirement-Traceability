"""Requirement CRUD with append-only text versions and deterministic diff retrieval."""

import difflib
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_user
from ..models import Project, Requirement, RequirementVersion, User
from ..schemas import (
    RequirementCreate,
    RequirementRead,
    RequirementUpdate,
    RequirementVersionCompare,
    RequirementVersionRead,
)
from .common import add_change, owned_project, owned_requirement


router = APIRouter(tags=["requirements"])


@router.post("/projects/{project_id}/requirements", response_model=RequirementRead, status_code=status.HTTP_201_CREATED)
def create_requirement(
    project_id: int,
    payload: RequirementCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Requirement:
    project = owned_project(db, project_id, user.id)
    requirement = Requirement(
        public_id=str(uuid.uuid4()),
        project_id=project.id,
        created_by=user.id,
        title=payload.title.strip(),
        priority=payload.priority,
        status=payload.status,
        current_version_number=1,
    )
    if not requirement.title:
        raise HTTPException(status_code=422, detail="Requirement title cannot be blank.")
    db.add(requirement)
    db.flush()
    db.add(
        RequirementVersion(
            requirement_id=requirement.id,
            version_number=1,
            description=payload.description,
            change_note="Initial version",
            created_by=user.id,
        )
    )
    add_change(db, project_id=project.id, actor_id=user.id, entity_type="requirement",
               entity_id=requirement.id, action="created", summary=f"Requirement '{requirement.title}' created as v1.")
    db.commit()
    db.refresh(requirement)
    return requirement


@router.get("/projects/{project_id}/requirements", response_model=list[RequirementRead])
def list_requirements(
    project_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Requirement]:
    owned_project(db, project_id, user.id)
    return db.query(Requirement).filter_by(project_id=project_id).order_by(Requirement.id).all()


@router.get("/requirements/{requirement_id}", response_model=RequirementRead)
def get_requirement(
    requirement_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Requirement:
    return owned_requirement(db, requirement_id, user.id)


@router.patch("/requirements/{requirement_id}", response_model=RequirementRead)
def update_requirement(
    requirement_id: int,
    payload: RequirementUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Requirement:
    requirement = (
        db.query(Requirement)
        .join(Project, Requirement.project_id == Project.id)
        .filter(Requirement.id == requirement_id, Project.owner_id == user.id)
        .with_for_update()
        .first()
    )
    if requirement is None:
        raise HTTPException(status_code=404, detail="Requirement was not found.")
    if payload.title is not None:
        requirement.title = payload.title.strip()
        if not requirement.title:
            raise HTTPException(status_code=422, detail="Requirement title cannot be blank.")
    if payload.priority is not None:
        requirement.priority = payload.priority
    if payload.status is not None:
        requirement.status = payload.status
    next_version = requirement.current_version_number + 1
    requirement.current_version_number = next_version
    db.add(
        RequirementVersion(
            requirement_id=requirement.id,
            version_number=next_version,
            description=payload.description,
            change_note=payload.change_note,
            created_by=user.id,
        )
    )
    add_change(db, project_id=requirement.project_id, actor_id=user.id, entity_type="requirement",
               entity_id=requirement.id, action="versioned",
               summary=f"Requirement '{requirement.title}' updated to v{next_version}.")
    db.commit()
    db.refresh(requirement)
    return requirement


@router.get("/requirements/{requirement_id}/versions", response_model=list[RequirementVersionRead])
def list_requirement_versions(
    requirement_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[RequirementVersion]:
    owned_requirement(db, requirement_id, user.id)
    return (
        db.query(RequirementVersion)
        .filter_by(requirement_id=requirement_id)
        .order_by(RequirementVersion.version_number)
        .all()
    )


@router.get("/requirements/{requirement_id}/versions/compare", response_model=RequirementVersionCompare)
def compare_requirement_versions(
    requirement_id: int,
    from_version: int = Query(ge=1),
    to_version: int = Query(ge=1),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    owned_requirement(db, requirement_id, user.id)
    versions = (
        db.query(RequirementVersion)
        .filter(
            RequirementVersion.requirement_id == requirement_id,
            RequirementVersion.version_number.in_([from_version, to_version]),
        )
        .all()
    )
    by_number = {version.version_number: version for version in versions}
    if from_version not in by_number or to_version not in by_number:
        raise HTTPException(status_code=404, detail="One or both requirement versions were not found.")
    before = by_number[from_version].description
    after = by_number[to_version].description
    diff = "\n".join(
        difflib.unified_diff(
            before.splitlines(),
            after.splitlines(),
            fromfile=f"requirement-v{from_version}",
            tofile=f"requirement-v{to_version}",
            lineterm="",
        )
    )
    return {
        "requirement_id": requirement_id,
        "from_version": from_version,
        "to_version": to_version,
        "identical": before == after,
        "unified_diff": diff,
    }


@router.get("/requirements/{requirement_id}/versions/{version_number}", response_model=RequirementVersionRead)
def get_requirement_version(
    requirement_id: int,
    version_number: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RequirementVersion:
    owned_requirement(db, requirement_id, user.id)
    version = db.query(RequirementVersion).filter_by(
        requirement_id=requirement_id, version_number=version_number
    ).first()
    if version is None:
        raise HTTPException(status_code=404, detail="Requirement version was not found.")
    return version
