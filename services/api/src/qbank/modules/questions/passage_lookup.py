"""Looking up passage checkpoints by id (shared by the question and passage services)."""

from collections.abc import Collection, Mapping
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from qbank.modules.questions.models import PassageRevision


def checkpoint_ids(session: Session, ids: Collection[UUID]) -> set[UUID]:
    """Which of these ids are checkpoints (frozen passage revisions) of the session's coaching.

    Row-level security hides every other coaching's revisions, and a working revision is not a
    checkpoint, so both look exactly like an id that does not exist.
    """
    if not ids:
        return set()
    return set(
        session.scalars(
            select(PassageRevision.id).where(
                PassageRevision.id.in_(ids), PassageRevision.frozen_at.is_not(None)
            )
        )
    )


def pinned_passage(content: Mapping[str, Any]) -> UUID | None:
    """The passage checkpoint a question depends on, if any (D-14)."""
    context = content.get("context")
    pin = context.get("passage_revision_id") if isinstance(context, Mapping) else None
    return UUID(pin) if isinstance(pin, str) else None


def checkpoint_bodies(session: Session, ids: Collection[UUID]) -> dict[UUID, Any]:
    """The text of each of these passage checkpoints; the same visibility as ``checkpoint_ids``."""
    if not ids:
        return {}
    rows = session.execute(
        select(PassageRevision.id, PassageRevision.content).where(
            PassageRevision.id.in_(ids), PassageRevision.frozen_at.is_not(None)
        )
    )
    return {row[0]: row[1].get("body") for row in rows}
