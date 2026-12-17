"""The embeddings Find similar compares (M11 11c, F-04; design note §5, §6, M11-D4; ADR-0031).

One row per question: the vector of the text the bank shows, made by the coaching's chosen model.
The row is derived, never the only copy of anything, and lives in the search module beside the bank
index it extends.

``queue_embedding`` runs inside every bank write (``save_entry``). It never calls a provider: it
works out the text and its hash and, when the stored vector is not for that exact text and model,
queues one job keyed by the question and the hash. Quick edits to the same text queue nothing new;
a changed text queues a new job, and the older one finds its text out of date and stops.
"""

import hashlib
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import ForeignKey, delete, select, text
from sqlalchemy.orm import Mapped, Session, mapped_column
from sqlalchemy.types import UserDefinedType

from qbank.core.db import Base
from qbank.core.jobs import enqueue
from qbank.core.tenancy import TenantContext

EMBED_JOB = "search.embed_question"
MAX_CHARS = 2_000  # M11-D4: at most this much of a question's text is sent, cut at a word


class HalfVector(UserDefinedType[Any]):
    """pgvector's ``halfvec(768)``. Only compared inside the database (``<=>``); the numbers are
    never read back into Python, and are written as text with ``save_embedding``."""

    cache_ok = True

    def get_col_spec(self, **_kw: Any) -> str:
        return "halfvec(768)"


class QuestionEmbedding(Base):
    """One question's vector (migration 0064). The vector is deferred: a plain read never loads
    it, and it is written with SQL (``save_embedding``)."""

    __tablename__ = "question_embeddings"

    organization_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id"), primary_key=True)
    master_id: Mapped[UUID] = mapped_column(primary_key=True)
    text_hash: Mapped[str]
    model_ref: Mapped[UUID]
    model_id: Mapped[str]
    dimensions: Mapped[int]
    truncated: Mapped[bool]
    embedded_at: Mapped[datetime]
    embedding: Mapped[Any] = mapped_column(HalfVector(), deferred=True)


def embedding_text(match_text: str) -> tuple[str, bool]:
    """The text sent for a question (its stem and options, already one line), and whether it was
    cut. A cut ends at the last space before the limit, unless that would lose most of it."""
    clean = match_text.strip()
    if len(clean) <= MAX_CHARS:
        return clean, False
    cut = clean[:MAX_CHARS]
    space = cut.rfind(" ")
    if space > MAX_CHARS // 2:
        cut = cut[:space]
    return cut.rstrip(), True


def text_hash(model_ref: UUID, text_sent: str) -> str:
    """Names the exact text and the model, so the same text is never embedded twice by one model,
    and choosing another model makes every question due again."""
    return hashlib.sha256(f"{model_ref}\n{text_sent}".encode()).hexdigest()


def stored_hash(session: Session, master_id: UUID) -> str | None:
    found: str | None = session.scalar(
        select(QuestionEmbedding.text_hash).where(QuestionEmbedding.master_id == master_id)
    )
    return found


def forget(session: Session, master_id: UUID) -> None:
    """Remove a question's vector (archived, or nothing left to embed)."""
    session.execute(delete(QuestionEmbedding).where(QuestionEmbedding.master_id == master_id))


def queue_embedding(
    session: Session,
    *,
    organization_id: UUID,
    master_id: UUID,
    match_text: str,
    is_archived: bool,
) -> None:
    """Called with every bank write, in its transaction. Queues the question's embedding when the
    coaching has Find similar on and the stored vector is not for this text and model."""
    # Imported here: the AI module reads questions, whose bank writes come through this module,
    # so a top-level import would be circular at start-up. The independence contract still holds.
    from qbank.modules.ai.public import embedding_target

    if is_archived:  # an archived question is not embedded and not found (M11-D8)
        forget(session, master_id)
        return
    target = embedding_target(session)
    if target is None:
        return  # switched off: vectors already made stay until an admin deletes them (§6)
    sent, _cut = embedding_text(match_text)
    if not sent:
        forget(session, master_id)
        return
    wanted = text_hash(target.model_ref, sent)
    if stored_hash(session, master_id) == wanted:
        return
    enqueue(
        session,
        EMBED_JOB,
        {"master_id": str(master_id), "hash": wanted},
        context=TenantContext(organization_id=organization_id, user_id=target.charged_user_id),
        idempotency_key=f"{master_id}:{wanted}",
        max_attempts=5,
    )


_SAVE = text(
    "INSERT INTO question_embeddings (organization_id, master_id, text_hash, model_ref, model_id,"
    " dimensions, embedding, truncated, embedded_at)"
    " VALUES (:organization_id, :master_id, :text_hash, :model_ref, :model_id, :dimensions,"
    " CAST(:embedding AS halfvec), :truncated, now())"
    " ON CONFLICT (organization_id, master_id) DO UPDATE SET text_hash = excluded.text_hash,"
    " model_ref = excluded.model_ref, model_id = excluded.model_id,"
    " dimensions = excluded.dimensions, embedding = excluded.embedding,"
    " truncated = excluded.truncated, embedded_at = excluded.embedded_at"
)


def save_embedding(
    session: Session,
    *,
    organization_id: UUID,
    master_id: UUID,
    hash_: str,
    model_ref: UUID,
    model_id: str,
    vector: tuple[float, ...],
    truncated: bool,
) -> None:
    """Write (or replace) the question's vector, in the coaching's own context."""
    session.execute(
        _SAVE,
        {
            "organization_id": organization_id,
            "master_id": master_id,
            "text_hash": hash_,
            "model_ref": model_ref,
            "model_id": model_id,
            "dimensions": len(vector),
            "embedding": "[" + ",".join(repr(float(x)) for x in vector) + "]",
            "truncated": truncated,
        },
    )


BACKFILL_JOB = "search.embed_backfill"
BACKFILL_BATCH = 100  # questions per provider call when preparing the whole bank (§6)


@dataclass(frozen=True, slots=True)
class Progress:
    """How far the coaching's bank is prepared for one model."""

    total: int  # questions that can be embedded: not archived, with some text
    ready: int  # of those, with a vector from this model
    due_chars: int  # characters still to send (each text counted up to the limit), for an estimate


def progress(session: Session, model_ref: UUID) -> Progress:
    row = session.execute(
        text(
            "SELECT count(*) AS total, count(e.master_id) AS ready,"
            " coalesce(sum(least(length(b.match_text), :most))"
            "   FILTER (WHERE e.master_id IS NULL), 0) AS due_chars"
            " FROM bank_index b LEFT JOIN question_embeddings e"
            "   ON e.organization_id = b.organization_id AND e.master_id = b.master_id"
            "   AND e.model_ref = :model"
            " WHERE NOT b.is_archived AND btrim(b.match_text) <> ''"
        ),
        {"model": model_ref, "most": MAX_CHARS},
    ).one()
    return Progress(int(row.total), int(row.ready), int(row.due_chars))


def due_batch(session: Session, model_ref: UUID, *, after: UUID | None) -> list[tuple[UUID, str]]:
    """The next questions in id order (after ``after``) with no vector from this model."""
    rows = session.execute(
        text(
            "SELECT b.master_id, b.match_text FROM bank_index b"
            " WHERE NOT b.is_archived AND btrim(b.match_text) <> ''"
            " AND (CAST(:after AS uuid) IS NULL OR b.master_id > CAST(:after AS uuid))"
            " AND NOT EXISTS (SELECT 1 FROM question_embeddings e"
            "   WHERE e.organization_id = b.organization_id AND e.master_id = b.master_id"
            "   AND e.model_ref = :model)"
            " ORDER BY b.master_id LIMIT :size"
        ),
        {"after": after, "model": model_ref, "size": BACKFILL_BATCH},
    ).all()
    return [(row.master_id, row.match_text) for row in rows]


def queue_backfill(
    session: Session,
    *,
    organization_id: UUID,
    run_id: UUID,
    user_id: UUID,
    after: UUID | None = None,
) -> None:
    """Queue the next batch of a preparation run (the first one when ``after`` is None)."""
    enqueue(
        session,
        BACKFILL_JOB,
        {"run": str(run_id), "after": str(after) if after else None},
        context=TenantContext(organization_id=organization_id, user_id=user_id),
        idempotency_key=f"{run_id}:{after or 'start'}",
        max_attempts=5,
    )


def delete_all(session: Session) -> int:
    """Remove every vector of the caller's coaching (row-level security keeps it to that one)."""
    removed = session.execute(text("DELETE FROM question_embeddings RETURNING master_id")).all()
    return len(removed)
