"""M14 14i. A saved paper. Each item points at the exact published version it was drawn with."""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import BigInteger, DateTime, ForeignKey, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from qbank.core.db import Base
from qbank.core.ids import new_id


class QuickTest(Base):
    __tablename__ = "quick_tests"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"))
    name: Mapped[str] = mapped_column(Text)
    seed: Mapped[int] = mapped_column(BigInteger)
    spec: Mapped[dict[str, Any]] = mapped_column(JSONB)
    total_seconds: Mapped[int]
    created_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class QuickTestItem(Base):
    __tablename__ = "quick_test_items"

    organization_id: Mapped[UUID]
    test_id: Mapped[UUID] = mapped_column(primary_key=True)
    position: Mapped[int] = mapped_column(primary_key=True)
    master_id: Mapped[UUID]
    code: Mapped[str] = mapped_column(Text)
    version_id: Mapped[UUID]
    revision_id: Mapped[UUID]
    question_type: Mapped[str] = mapped_column(Text)
    marks_correct: Mapped[int]
    marks_wrong: Mapped[int]
