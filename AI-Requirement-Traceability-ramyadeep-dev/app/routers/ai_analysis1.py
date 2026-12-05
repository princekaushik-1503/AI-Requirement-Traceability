
"""AI-powered requirement drift and impact analysis endpoint."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_user
from ..models import Project, Requirement, RequirementVersion, User

import re
import sys
from pathlib import Path
router = APIRouter(tags=["AI Analysis"])
AI_ENGINE_PATH = Path(__file__).resolve().parents[3] / "ai-engine"
if str(AI_ENGINE_PATH) not in sys.path:
    sys.path.insert(0, str(AI_ENGINE_PATH))

from main import analyze_requirement_change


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

    stop_words = {
        "a", "the", "and", "to", "using", "their", "with",
        "of", "in", "is", "shall", "system", "allow",
        "registered", "users", "user", "log", "securely"
    }

    old_terms = set(re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", old_text.lower()))
    new_terms = set(re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", new_text.lower()))

    old_terms -= stop_words
    new_terms -= stop_words

    try:
        ai_result = analyze_requirement_change(old_text, new_text)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"AI analysis failed: {type(exc).__name__}",
        ) from exc

    return {
        "requirement_id": requirement_id,
        "from_version": from_version,
        "to_version": to_version,
        "old_requirement": old_text,
        "new_requirement": new_text,
        "drift": ai_result["drift"],
        "impact": ai_result["impact"],
        "note": "AI-powered drift and impact analysis completed using the AI engine's current analysis data.",
    }
