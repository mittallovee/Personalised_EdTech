from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import PermissionDenied
from qbank.core.permissions import may_see_review_queue
from qbank.modules.questions.public import (
    QueueCounts,
    QueueFilters,
    QueueRow,
    Reviewer,
    State,
    list_queue,
    list_reviewers,
    my_subjects,
    queue_counts,
    set_subjects,
)

__all__ = ["Reviewer", "counts", "list_reviewers", "queue", "set_subjects"]


def _require_queue_access(principal: Principal) -> None:
    """Holders of at least one review grant, and admins. Everyone else is refused; the grant comes
    from the database on every request, never from the client."""
    if not may_see_review_queue(principal):
        raise PermissionDenied("You don't have permission to do this.")


def queue(
    session: Session,
    principal: Principal,
    *,
    state: State | None,
    subject_id: UUID | None,
    chapter_id: UUID | None,
    author_id: UUID | None,
    language: str | None,
    older_than_days: int | None,
    mine: bool,
    limit: int,
    after: tuple[datetime, UUID] | None,
) -> tuple[list[QueueRow], bool]:
    _require_queue_access(principal)
    filters = QueueFilters(
        state=state,
        subject_id=subject_id,
        chapter_id=chapter_id,
        author_id=author_id,
        language=language,
        older_than_days=older_than_days,
        # With no subject of their own, "mine" shows everything rather than nothing.
        subject_ids=my_subjects(session, principal) if mine else (),
    )
    return list_queue(session, principal, filters, limit=limit, after=after)


def counts(session: Session, principal: Principal) -> QueueCounts:
    _require_queue_access(principal)
    return queue_counts(session, principal)
