"""Tables of "Suggest links" (migration 0058, M10 10d): a run per press of the button, and its
batches of concepts. Never deleted: a run is the record of what the AI was asked and its cost."""

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Numeric, String, Uuid, func
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from qbank.core.db import Base
from qbank.core.ids import new_id


class ConceptLinkRun(Base):
    __tablename__ = "concept_link_runs"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"))
    discipline: Mapped[str] = mapped_column(String(400))  # the subjects' shared name key
    subject_id: Mapped[UUID]  # the subject node the admin picked
    requested_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    model_ref: Mapped[UUID]
    prompt_version: Mapped[str] = mapped_column(String(40))
    prompt_hash: Mapped[str] = mapped_column(String(80))
    state: Mapped[str] = mapped_column(String(20), default="RUNNING")
    concepts_total: Mapped[int]
    batches_total: Mapped[int]
    batches_done: Mapped[int] = mapped_column(default=0)
    batches_failed: Mapped[int] = mapped_column(default=0)
    estimate_usd: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    cost_usd: Mapped[Decimal] = mapped_column(Numeric(12, 6), default=Decimal(0))
    proposed: Mapped[int] = mapped_column(default=0)
    dropped: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    error_code: Mapped[str | None] = mapped_column(String(80))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ConceptLinkBatch(Base):
    __tablename__ = "concept_link_batches"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID]
    run_id: Mapped[UUID]
    batch_no: Mapped[int]
    concept_ids: Mapped[list[UUID]] = mapped_column(ARRAY(Uuid))
    state: Mapped[str] = mapped_column(String(20), default="PENDING")
    ledger_id: Mapped[UUID | None]
    error_code: Mapped[str | None] = mapped_column(String(80))
    proposed: Mapped[int] = mapped_column(default=0)
    dropped: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    cost_usd: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
