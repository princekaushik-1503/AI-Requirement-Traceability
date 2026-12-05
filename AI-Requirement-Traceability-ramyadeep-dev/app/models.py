"""Relational PostgreSQL models for requirements, code snapshots, tests and trace links."""

from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")


class Project(Base):
    __tablename__ = "projects"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    __table_args__ = (UniqueConstraint("owner_id", "name", name="uq_project_owner_name"),)


class Requirement(Base):
    __tablename__ = "requirements"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    public_id: Mapped[str] = mapped_column(String(36), nullable=False, unique=True, index=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="RESTRICT"), nullable=False, index=True)
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    priority: Mapped[str] = mapped_column(String(16), nullable=False, default="medium")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="draft")
    current_version_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    versions: Mapped[list["RequirementVersion"]] = relationship(back_populates="requirement", order_by="RequirementVersion.version_number")
    __table_args__ = (
        UniqueConstraint("project_id", "public_id", name="uq_requirement_project_public"),
        CheckConstraint("priority IN ('low','medium','high','critical')", name="ck_requirement_priority"),
        CheckConstraint("status IN ('draft','approved','implemented','verified','deprecated')", name="ck_requirement_status"),
    )


class RequirementVersion(Base):
    __tablename__ = "requirement_versions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    requirement_id: Mapped[int] = mapped_column(ForeignKey("requirements.id", ondelete="RESTRICT"), nullable=False, index=True)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    change_note: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    requirement: Mapped[Requirement] = relationship(back_populates="versions")
    __table_args__ = (UniqueConstraint("requirement_id", "version_number", name="uq_requirement_version"),)


class SourceSnapshot(Base):
    __tablename__ = "source_snapshots"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="RESTRICT"), nullable=False, index=True)
    uploaded_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    files: Mapped[list["UploadedSourceFile"]] = relationship(order_by="UploadedSourceFile.relative_path")
    components: Mapped[list["CodeComponent"]] = relationship(order_by="CodeComponent.id")
    dependencies: Mapped[list["ExtractedDependency"]] = relationship(order_by="ExtractedDependency.id")
    test_cases: Mapped[list["TestCase"]] = relationship(order_by="TestCase.id")
    __table_args__ = (CheckConstraint("kind IN ('source','tests')", name="ck_snapshot_kind"),)


class UploadedSourceFile(Base):
    __tablename__ = "uploaded_source_files"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    snapshot_id: Mapped[int] = mapped_column(ForeignKey("source_snapshots.id", ondelete="RESTRICT"), nullable=False, index=True)
    relative_path: Mapped[str] = mapped_column(String(500), nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    source_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (UniqueConstraint("snapshot_id", "relative_path", name="uq_snapshot_file_path"),)


class CodeComponent(Base):
    __tablename__ = "code_components"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    snapshot_id: Mapped[int] = mapped_column(ForeignKey("source_snapshots.id", ondelete="RESTRICT"), nullable=False, index=True)
    source_file_id: Mapped[int] = mapped_column(ForeignKey("uploaded_source_files.id", ondelete="RESTRICT"), nullable=False, index=True)
    component_key: Mapped[str] = mapped_column(String(800), nullable=False)
    component_type: Mapped[str] = mapped_column(String(24), nullable=False)
    name: Mapped[str] = mapped_column(String(240), nullable=False)
    qualified_name: Mapped[str] = mapped_column(String(800), nullable=False)
    parent_class: Mapped[str | None] = mapped_column(String(800))
    arguments_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    line_number: Mapped[int] = mapped_column(Integer, nullable=False)
    end_line_number: Mapped[int] = mapped_column(Integer, nullable=False)
    __table_args__ = (UniqueConstraint("snapshot_id", "component_key", name="uq_snapshot_component_key"),)


class ExtractedDependency(Base):
    __tablename__ = "extracted_dependencies"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    snapshot_id: Mapped[int] = mapped_column(ForeignKey("source_snapshots.id", ondelete="RESTRICT"), nullable=False, index=True)
    source_file_id: Mapped[int] = mapped_column(ForeignKey("uploaded_source_files.id", ondelete="RESTRICT"), nullable=False, index=True)
    source_component_id: Mapped[int | None] = mapped_column(ForeignKey("code_components.id", ondelete="RESTRICT"), index=True)
    target_component_id: Mapped[int | None] = mapped_column(ForeignKey("code_components.id", ondelete="RESTRICT"), index=True)
    dependency_type: Mapped[str] = mapped_column(String(16), nullable=False)
    target_name: Mapped[str] = mapped_column(String(800), nullable=False)
    line_number: Mapped[int] = mapped_column(Integer, nullable=False)
    __table_args__ = (CheckConstraint("dependency_type IN ('import','inherits','calls')", name="ck_dependency_type"),)


class TestCase(Base):
    __tablename__ = "test_cases"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="RESTRICT"), nullable=False, index=True)
    snapshot_id: Mapped[int] = mapped_column(ForeignKey("source_snapshots.id", ondelete="RESTRICT"), nullable=False, index=True)
    source_file_id: Mapped[int] = mapped_column(ForeignKey("uploaded_source_files.id", ondelete="RESTRICT"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(240), nullable=False)
    qualified_name: Mapped[str] = mapped_column(String(800), nullable=False)
    framework: Mapped[str] = mapped_column(String(16), nullable=False)
    line_number: Mapped[int] = mapped_column(Integer, nullable=False)
    end_line_number: Mapped[int] = mapped_column(Integer, nullable=False)
    __table_args__ = (UniqueConstraint("snapshot_id", "qualified_name", name="uq_snapshot_test_case"),)


class TraceabilityLink(Base):
    __tablename__ = "traceability_links"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="RESTRICT"), nullable=False, index=True)
    requirement_id: Mapped[int] = mapped_column(ForeignKey("requirements.id", ondelete="RESTRICT"), nullable=False, index=True)
    code_component_id: Mapped[int | None] = mapped_column(ForeignKey("code_components.id", ondelete="RESTRICT"), index=True)
    test_case_id: Mapped[int | None] = mapped_column(ForeignKey("test_cases.id", ondelete="RESTRICT"), index=True)
    origin: Mapped[str] = mapped_column(String(16), nullable=False, default="manual")
    provenance: Mapped[str] = mapped_column(String(500), nullable=False, default="Manually created by project owner")
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (
        CheckConstraint("(code_component_id IS NOT NULL) <> (test_case_id IS NOT NULL)", name="ck_trace_link_one_target"),
        CheckConstraint("origin IN ('manual','ai')", name="ck_trace_link_origin"),
        Index("ix_trace_links_project_active", "project_id", "active"),
    )


class ChangeRecord(Base):
    __tablename__ = "change_history"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="RESTRICT"), nullable=False, index=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    entity_type: Mapped[str] = mapped_column(String(32), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(64), nullable=False)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    summary: Mapped[str] = mapped_column(String(800), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
