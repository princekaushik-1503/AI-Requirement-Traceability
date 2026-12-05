"""Shared project authorization and change-history helpers."""

from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..models import ChangeRecord, Project, Requirement


def owned_project(db: Session, project_id: int, user_id: int) -> Project:
    project = db.query(Project).filter_by(id=project_id, owner_id=user_id).first()
    if project is None:
        # Do not reveal that a project belonging to another user exists.
        raise HTTPException(status_code=404, detail="Project was not found.")
    return project


def owned_requirement(db: Session, requirement_id: int, user_id: int) -> Requirement:
    requirement = (
        db.query(Requirement)
        .join(Project, Requirement.project_id == Project.id)
        .filter(Requirement.id == requirement_id, Project.owner_id == user_id)
        .first()
    )
    if requirement is None:
        raise HTTPException(status_code=404, detail="Requirement was not found.")
    return requirement


def add_change(
    db: Session,
    *,
    project_id: int,
    actor_id: int,
    entity_type: str,
    entity_id: int | str,
    action: str,
    summary: str,
) -> None:
    db.add(
        ChangeRecord(
            project_id=project_id,
            actor_id=actor_id,
            entity_type=entity_type,
            entity_id=str(entity_id),
            action=action,
            summary=summary[:800],
        )
    )
