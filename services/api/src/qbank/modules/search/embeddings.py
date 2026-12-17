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
