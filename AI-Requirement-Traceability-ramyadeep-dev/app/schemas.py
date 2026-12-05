"""Typed API request and response schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class APIErrorDetail(BaseModel):
    code: str
    message: str
    request_id: str
    details: list[dict[str, str]] | None = None


class APIError(BaseModel):
    error: APIErrorDetail


class UserRegister(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=10, max_length=256)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        result = value.strip().lower()
        if "@" not in result or result.startswith("@") or result.endswith("@"):
            raise ValueError("Provide a valid email address.")
        return result


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    created_at: datetime


class TokenRead(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    description: str = Field(default="", max_length=10000)


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=10000)

    @model_validator(mode="after")
    def require_a_change(self):
        if self.name is None and self.description is None:
            raise ValueError("Provide at least one project field to update.")
        return self


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    description: str
    created_at: datetime
    updated_at: datetime


class RequirementCreate(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    description: str = Field(min_length=1, max_length=30000)
    priority: Literal["low", "medium", "high", "critical"] = "medium"
    status: Literal["draft", "approved", "implemented", "verified", "deprecated"] = "draft"


class RequirementUpdate(BaseModel):
    description: str = Field(min_length=1, max_length=30000)
    change_note: str = Field(default="", max_length=500)
    title: str | None = Field(default=None, min_length=1, max_length=240)
    priority: Literal["low", "medium", "high", "critical"] | None = None
    status: Literal["draft", "approved", "implemented", "verified", "deprecated"] | None = None


class RequirementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    public_id: str
    project_id: int
    title: str
    priority: str
    status: str
    current_version_number: int
    created_at: datetime
    updated_at: datetime


class RequirementVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    requirement_id: int
    version_number: int
    description: str
    change_note: str
    created_by: int
    created_at: datetime


class RequirementVersionCompare(BaseModel):
    requirement_id: int
    from_version: int
    to_version: int
    identical: bool
    unified_diff: str


class SourceSnapshotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    project_id: int
    original_filename: str
    kind: str
    sha256: str
    created_at: datetime
    file_count: int
    component_count: int = 0
    dependency_count: int = 0
    test_case_count: int = 0


class UploadedFileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    snapshot_id: int
    relative_path: str
    sha256: str
    created_at: datetime


class CodeComponentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    snapshot_id: int
    source_file_id: int
    component_key: str
    component_type: str
    name: str
    qualified_name: str
    parent_class: str | None
    arguments: list[str]
    line_number: int
    end_line_number: int


class DependencyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    snapshot_id: int
    source_file_id: int
    source_component_id: int | None
    target_component_id: int | None
    dependency_type: str
    target_name: str
    line_number: int


class TestCaseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    project_id: int
    snapshot_id: int
    source_file_id: int
    name: str
    qualified_name: str
    framework: str
    line_number: int
    end_line_number: int


class TraceabilityLinkCreate(BaseModel):
    requirement_id: int
    code_component_id: int | None = None
    test_case_id: int | None = None
    provenance: str = Field(default="Manually created by project owner", min_length=1, max_length=500)

    @model_validator(mode="after")
    def exactly_one_target(self):
        if (self.code_component_id is None) == (self.test_case_id is None):
            raise ValueError("Provide exactly one target: code_component_id or test_case_id.")
        return self


class TraceabilityLinkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    project_id: int
    requirement_id: int
    code_component_id: int | None
    test_case_id: int | None
    origin: str
    provenance: str
    active: bool
    created_by: int
    created_at: datetime


class ChangeRecordRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    project_id: int
    actor_id: int | None
    entity_type: str
    entity_id: str
    action: str
    summary: str
    created_at: datetime
