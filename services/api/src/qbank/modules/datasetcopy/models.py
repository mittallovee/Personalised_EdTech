"""The ``dataset_copies`` table (migration 0076): the platform's record of each copy."""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from qbank.core.db import Base
from qbank.core.ids import new_id


class DatasetCopy(Base):
    __tablename__ = "dataset_copies"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    source_organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"))
    target_organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"))
    source_name: Mapped[str]
    target_name: Mapped[str]
    state: Mapped[str] = mapped_column(String(20), default="REQUESTED")
    requested_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    approved_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    accepted_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    declined_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    counts: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    scope: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)  # M14-D6 (14h)
    result: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    failure: Mapped[str | None]
    revision: Mapped[int] = mapped_column(default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
