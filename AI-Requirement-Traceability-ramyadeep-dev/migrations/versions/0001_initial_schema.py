"""Initial PostgreSQL schema for requirement traceability.

Revision ID: 0001_initial
Revises:
"""
from alembic import op

from app.database import Base
from app import models  # noqa: F401 - register model metadata


revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Initial baseline migration. create_all only creates absent tables/indexes;
    # it never truncates existing tables or rewrites rows.
    Base.metadata.create_all(bind=op.get_bind(), checkfirst=True)


def downgrade() -> None:
    # Historical traceability data is preserved; destructive downgrades are refused.
    raise RuntimeError("Destructive downgrade is disabled. Take a backup and plan a reviewed migration.")
