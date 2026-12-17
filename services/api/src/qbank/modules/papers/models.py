"""Tenant-owned paper drafts and append-only published snapshots."""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, ForeignKeyConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from qbank.core.db import Base
from qbank.core.ids import new_id


class Paper(Base):
    __tablename__ = "test_papers"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"))
    created_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    draft: Mapped[dict[str, Any]] = mapped_column(JSONB)
    pins: Mapped[dict[str, str]] = mapped_column(JSONB)
    revision: Mapped[int]
    latest_version: Mapped[int]
    last_published_revision: Mapped[int | None]
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PaperVersion(Base):
    __tablename__ = "test_paper_versions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "paper_id"], ["test_papers.organization_id", "test_papers.id"]
        ),
    )

    paper_id: Mapped[UUID] = mapped_column(primary_key=True)
    number: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[UUID]
    published_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    published_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    hash: Mapped[str]
    snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB)
