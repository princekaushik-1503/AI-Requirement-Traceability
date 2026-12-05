"""Manual requirement-to-code and requirement-to-test links with history."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_user
from ..models import CodeComponent, Project, Requirement, SourceSnapshot, TestCase, TraceabilityLink, User
from ..schemas import TraceabilityLinkCreate, TraceabilityLinkRead
from .common import add_change, owned_project


router = APIRouter(tags=["traceability"])


@router.post("/projects/{project_id}/traceability-links", response_model=TraceabilityLinkRead, status_code=status.HTTP_201_CREATED)
def create_traceability_link(
    project_id: int,
    payload: TraceabilityLinkCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TraceabilityLink:
    owned_project(db, project_id, user.id)
    requirement = db.query(Requirement).filter_by(id=payload.requirement_id, project_id=project_id).first()
    if requirement is None:
        raise HTTPException(status_code=404, detail="Requirement was not found in this project.")
    if payload.code_component_id is not None:
        target = (
            db.query(CodeComponent)
            .join(SourceSnapshot, CodeComponent.snapshot_id == SourceSnapshot.id)
            .filter(CodeComponent.id == payload.code_component_id, SourceSnapshot.project_id == project_id)
            .first()
        )
        if target is None:
            raise HTTPException(status_code=404, detail="Code component was not found in this project.")
    else:
        target = db.query(TestCase).filter_by(id=payload.test_case_id, project_id=project_id).first()
        if target is None:
            raise HTTPException(status_code=404, detail="Test case was not found in this project.")
    link = TraceabilityLink(
        project_id=project_id,
        requirement_id=requirement.id,
        code_component_id=payload.code_component_id,
        test_case_id=payload.test_case_id,
        origin="manual",
        provenance=payload.provenance,
        active=True,
        created_by=user.id,
    )
    db.add(link)
    db.flush()
    add_change(db, project_id=project_id, actor_id=user.id, entity_type="traceability_link",
               entity_id=link.id, action="created", summary=f"Manual traceability link created for requirement {requirement.public_id}.")
    db.commit()
    db.refresh(link)
    return link


@router.get("/projects/{project_id}/traceability-links", response_model=list[TraceabilityLinkRead])
def list_traceability_links(
    project_id: int,
    include_inactive: bool = False,
    requirement_id: int | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TraceabilityLink]:
    owned_project(db, project_id, user.id)
    query = db.query(TraceabilityLink).filter_by(project_id=project_id)
    if not include_inactive:
        query = query.filter_by(active=True)
    if requirement_id is not None:
        query = query.filter_by(requirement_id=requirement_id)
    return query.order_by(TraceabilityLink.id).all()


@router.get("/projects/{project_id}/traceability-links/{link_id}", response_model=TraceabilityLinkRead)
def get_traceability_link(
    project_id: int,
    link_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TraceabilityLink:
    owned_project(db, project_id, user.id)
    link = db.query(TraceabilityLink).filter_by(id=link_id, project_id=project_id).first()
    if link is None:
        raise HTTPException(status_code=404, detail="Traceability link was not found.")
    return link


@router.delete("/projects/{project_id}/traceability-links/{link_id}", response_model=TraceabilityLinkRead)
def deactivate_traceability_link(
    project_id: int,
    link_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TraceabilityLink:
    owned_project(db, project_id, user.id)
    link = db.query(TraceabilityLink).filter_by(id=link_id, project_id=project_id).with_for_update().first()
    if link is None:
        raise HTTPException(status_code=404, detail="Traceability link was not found.")
    if link.active:
        link.active = False
        add_change(db, project_id=project_id, actor_id=user.id, entity_type="traceability_link",
                   entity_id=link.id, action="deactivated", summary="Traceability link deactivated; historical record retained.")
        db.commit()
        db.refresh(link)
    return link
