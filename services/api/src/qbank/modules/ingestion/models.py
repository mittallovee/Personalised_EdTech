"""Tables of the ingestion module (migration 0044 onwards)."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from qbank.core.db import Base
from qbank.core.ids import new_id


class IngestFile(Base):
    __tablename__ = "ingest_files"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"))
    uploaded_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    file_name: Mapped[str]
    kind: Mapped[str] = mapped_column(String(8))
    byte_size: Mapped[int]
    sha256: Mapped[str] = mapped_column(String(64))
    storage_key: Mapped[str]
    state: Mapped[str] = mapped_column(String(16), default="UPLOADED")
    page_count: Mapped[int | None]
    error_code: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # Deleting the original for good (migration 0068, M13 13c): asked for, then done.
    purge_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    purged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class IngestPage(Base):
    __tablename__ = "ingest_pages"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID]
    file_id: Mapped[UUID]
    page_no: Mapped[int]
    state: Mapped[str] = mapped_column(String(8))
    image_key: Mapped[str | None]
    thumb_key: Mapped[str | None]
    width: Mapped[int | None]
    height: Mapped[int | None]
    # Bytes of the picture, thumbnail and figure crops kept for the page (migration 0067). NULL
    # means not counted yet (a page made before it), never zero.
    image_bytes: Mapped[int | None]
    text: Mapped[str | None]
    figures: Mapped[list[dict[str, object]]] = mapped_column(JSONB, default=list)
    warnings: Mapped[list[str]] = mapped_column(JSONB, default=list)
    error_code: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class IngestSettings(Base):
    __tablename__ = "ingest_settings"

    organization_id: Mapped[UUID] = mapped_column(primary_key=True)
    model_id: Mapped[UUID | None]
    revision: Mapped[int] = mapped_column(default=1)
    updated_by: Mapped[UUID]
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class IngestRun(Base):
    __tablename__ = "ingest_runs"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID]
    file_id: Mapped[UUID]
    requested_by: Mapped[UUID]
    model_ref: Mapped[UUID]
    prompt_version: Mapped[str]
    prompt_hash: Mapped[str]
    state: Mapped[str] = mapped_column(String(10), default="RUNNING")
    pages_total: Mapped[int]
    pages_done: Mapped[int] = mapped_column(default=0)
    pages_failed: Mapped[int] = mapped_column(default=0)
    error_code: Mapped[str | None]
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class IngestRunPage(Base):
    __tablename__ = "ingest_run_pages"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID]
    run_id: Mapped[UUID]
    page_no: Mapped[int]
    state: Mapped[str] = mapped_column(String(8))
    ledger_id: Mapped[UUID]
    error_code: Mapped[str | None]
    page_kind: Mapped[str | None]  # what the page was (migration 0052)
    paper_title: Mapped[str | None]  # the title or code of the paper, if a header showed one
    candidate_count: Mapped[int] = mapped_column(default=0)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class IngestCandidate(Base):
    __tablename__ = "ingest_candidates"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID]
    file_id: Mapped[UUID]
    run_id: Mapped[UUID]
    page_no: Mapped[int]
    ordinal: Mapped[int]
    region: Mapped[dict[str, float] | None] = mapped_column(JSONB)
    raw: Mapped[dict[str, object]] = mapped_column(JSONB)
    content: Mapped[dict[str, object]] = mapped_column(JSONB)
    findings: Mapped[list[dict[str, str]]] = mapped_column(JSONB, default=list)
    confidence: Mapped[str] = mapped_column(String(6))
    warnings: Mapped[list[str]] = mapped_column(JSONB, default=list)
    printed_number: Mapped[str | None]  # the number as the page prints it (migration 0052)
    section: Mapped[str | None]
    pairing: Mapped[str] = mapped_column(String(10), default="NONE")  # migration 0054
    key_entry_id: Mapped[UUID | None]  # the key line it was matched to: a suggestion, never content
    pairing_note: Mapped[str | None]
    state: Mapped[str] = mapped_column(String(10), default="NEW")
    question_id: Mapped[UUID | None]
    reject_reason: Mapped[str | None]
    revision: Mapped[int] = mapped_column(default=1)
    decided_by: Mapped[UUID | None]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class IngestCandidateEvent(Base):
    __tablename__ = "ingest_candidate_events"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID]
    candidate_id: Mapped[UUID]
    actor_user_id: Mapped[UUID | None]
    action: Mapped[str]
    detail: Mapped[dict[str, object]] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class IngestKeyEntry(Base):
    """One line of an answer-key or solutions page (migration 0052, M9 G-07). Evidence only."""

    __tablename__ = "ingest_key_entries"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID]
    file_id: Mapped[UUID]
    run_id: Mapped[UUID]
    page_no: Mapped[int]
    ordinal: Mapped[int]
    number: Mapped[str]
    section: Mapped[str | None]
    answer_text: Mapped[str | None]
    solution_text: Mapped[str | None]
    confidence: Mapped[str] = mapped_column(String(6))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class GoldenSet(Base):
    __tablename__ = "golden_sets"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID]
    name: Mapped[str]
    kind: Mapped[str] = mapped_column(String(12), default="PRINTED", server_default="PRINTED")
    created_by: Mapped[UUID]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class GoldenCase(Base):
    __tablename__ = "golden_cases"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID]
    set_id: Mapped[UUID]
    file_id: Mapped[UUID]
    page_no: Mapped[int]
    candidate_id: Mapped[UUID]
    expected: Mapped[dict[str, object]] = mapped_column(JSONB)
    created_by: Mapped[UUID]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class IngestGroup(Base):
    """One paper and the files that belong to it (migration 0053, M9 G-07)."""

    __tablename__ = "ingest_groups"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[UUID]
    label: Mapped[str]
    title_key: Mapped[
        str | None
    ]  # the cleaned title the AI joined files by (None: a person's group)
    source: Mapped[str] = mapped_column(String(6))  # AI or PERSON
    created_by: Mapped[UUID | None]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class IngestGroupFile(Base):
    """A file's place in a group: its role, who decided it, and why (migration 0053)."""

    __tablename__ = "ingest_group_files"

    file_id: Mapped[UUID] = mapped_column(primary_key=True)
    organization_id: Mapped[UUID]
    group_id: Mapped[UUID]
    role: Mapped[str] = mapped_column(String(10))
    source: Mapped[str] = mapped_column(String(6))  # AI or PERSON: a person's choice is final
    evidence: Mapped[str | None]
    changed_by: Mapped[UUID | None]
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
