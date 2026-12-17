"""The tables of "Make variants" (migration 0066, M11 11f, H-11)."""

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from qbank.core.db import Base
from qbank.core.ids import new_id


class VariantRequest(Base):
    """One person's request for variants of one question."""

    __tablename__ = "variant_requests"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"))
    source_master_id: Mapped[UUID]
    source_revision_id: Mapped[UUID]
    source_revision: Mapped[int] = mapped_column(Integer)
    source_version_number: Mapped[int] = mapped_column(Integer)
    requested_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    model_ref: Mapped[UUID]
    instruction: Mapped[str] = mapped_column(default="")
    groups: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    prompt_version: Mapped[str] = mapped_column(String(40))
    state: Mapped[str] = mapped_column(String(10))
    proposed: Mapped[int] = mapped_column(Integer, default=0)
    dropped: Mapped[dict[str, int]] = mapped_column(JSONB, default=dict)
    cost_usd: Mapped[Decimal] = mapped_column(Numeric(14, 6), default=Decimal(0))
    error_code: Mapped[str | None] = mapped_column(String(60))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), server_default=func.now()
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class VariantItem(Base):
    """One variant of a request: its target and how it ended."""

    __tablename__ = "variant_items"

    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"), primary_key=True)
    request_id: Mapped[UUID] = mapped_column(primary_key=True)
    item_no: Mapped[int] = mapped_column(Integer, primary_key=True)
    question_type: Mapped[str] = mapped_column(String(30))
    difficulty: Mapped[int | None] = mapped_column(Integer)
    state: Mapped[str] = mapped_column(String(10))
    reason: Mapped[str | None] = mapped_column(String(60))
    content: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    ledger_id: Mapped[UUID | None]
    cost_usd: Mapped[Decimal | None] = mapped_column(Numeric(14, 6))
    created_question_id: Mapped[UUID | None]
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
