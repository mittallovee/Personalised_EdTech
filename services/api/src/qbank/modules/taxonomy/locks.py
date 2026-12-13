"""One lock per coaching for its syllabus, so an import is applied against a syllabus that cannot
change underneath it.

Every change to a syllabus item or a concept takes the lock in *shared* mode (changes go on side
by side, as before). Applying an import takes it *exclusively*: it waits for changes in progress,
holds off new ones until it commits, and so checks "has the syllabus changed since the preview?"
and writes without anyone slipping a change in between. Both are held until the transaction ends.
Always taken before any row lock, so the two kinds of caller cannot deadlock each other.

A second lock per coaching serialises the making of import previews (K-10b): the sweep that expires
old ones and the insert of the new one happen as one step, so two uploads at once cannot both
find room and leave more than the allowed number.
"""

from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from qbank.core.auth import Principal

_SHARED = text("SELECT pg_advisory_xact_lock_shared(hashtextextended(:name, 0))")
_EXCLUSIVE = text("SELECT pg_advisory_xact_lock(hashtextextended(:name, 0))")


def _name(organization_id: UUID) -> dict[str, str]:
    return {"name": f"syllabus:{organization_id}"}


def lock_import_previews(session: Session, organization_id: UUID) -> None:
    """Held until the transaction ends: the next upload of this coaching waits for this one."""
    session.execute(_EXCLUSIVE, {"name": f"import-previews:{organization_id}"})


def lock_concept_links(session: Session, organization_id: UUID) -> None:
    """One writer of prerequisite links at a time per coaching (ADR-0030). The database trigger
    takes the same lock by the same name, so this is re-entered there, never waited for twice.
    Taken after the shared syllabus lock and before any row lock."""
    session.execute(_EXCLUSIVE, {"name": f"concept-links:{organization_id}"})


def lock_syllabus_for_change(session: Session, principal: Principal) -> None:
    organization_id = principal.tenant_context.organization_id
    if organization_id is not None:  # a caller with no coaching has been refused already
        session.execute(_SHARED, _name(organization_id))


def lock_syllabus_for_import(session: Session, organization_id: UUID) -> None:
    session.execute(_EXCLUSIVE, _name(organization_id))
