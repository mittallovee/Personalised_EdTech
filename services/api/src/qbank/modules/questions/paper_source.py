"""Read the exact published bank content eligible for a test paper (J-01)."""

from dataclasses import dataclass
from typing import Any
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from qbank.modules.questions.models import (
    PassageRevision,
    PublishedVersion,
    QuestionLink,
    QuestionMaster,
    QuestionRevision,
)


@dataclass(frozen=True, slots=True)
class PaperSource:
    master_id: UUID
    code: str
    version_id: UUID
    revision_id: UUID
    content_hash: str
    content: dict[str, Any]
    passage_revision_id: UUID | None
    passage: dict[str, Any] | None


def paper_sources(
    session: Session, organization_id: UUID, ids: list[UUID]
) -> dict[UUID, PaperSource]:
    if not ids:
        return {}
    rows = session.execute(
        select(QuestionMaster, PublishedVersion, QuestionRevision)
        .join(
            PublishedVersion,
            and_(
                PublishedVersion.organization_id == QuestionMaster.organization_id,
                PublishedVersion.version_id == QuestionMaster.published_version_id,
            ),
        )
        .join(
            QuestionRevision,
            and_(
                QuestionRevision.organization_id == PublishedVersion.organization_id,
                QuestionRevision.id == PublishedVersion.revision_id,
            ),
        )
        .where(
            QuestionMaster.organization_id == organization_id,
            QuestionMaster.id.in_(ids),
            QuestionMaster.archived_at.is_(None),
            QuestionRevision.frozen_at.is_not(None),
        )
    ).all()
    linked = {}
    for master, _, revision in rows:
        context = revision.content.get("context")
        if isinstance(context, dict) and context.get("passage_revision_id"):
            linked[master.id] = UUID(context["passage_revision_id"])
    passages = {}
    if linked:
        passages = {
            item.id: item.content
            for item in session.scalars(
                select(PassageRevision).where(
                    PassageRevision.organization_id == organization_id,
                    PassageRevision.id.in_(set(linked.values())),
                    PassageRevision.frozen_at.is_not(None),
                )
            )
        }
    return {
        master.id: PaperSource(
            master.id,
            master.code,
            publication.version_id,
            revision.id,
            publication.content_hash,
            revision.content,
            linked.get(master.id),
            passages.get(linked[master.id]) if master.id in linked else None,
        )
        for master, publication, revision in rows
        if master.id not in linked or linked[master.id] in passages
    }


def paper_ancestors(
    session: Session, organization_id: UUID, ids: list[UUID]
) -> dict[UUID, set[UUID]]:
    """Walk variant and translation lineages, including chains. UNION terminates on a cycle."""
    if not ids:
        return {}
    ancestry = (
        select(
            QuestionLink.target_master_id.label("child"),
            QuestionLink.source_master_id.label("ancestor"),
        )
        .where(
            QuestionLink.organization_id == organization_id,
            QuestionLink.target_master_id.in_(ids),
            QuestionLink.kind.in_(("VARIANT", "TRANSLATION")),
        )
        .cte(recursive=True)
    )
    ancestry = ancestry.union(
        select(ancestry.c.child, QuestionLink.source_master_id)
        .join(QuestionLink, QuestionLink.target_master_id == ancestry.c.ancestor)
        .where(
            QuestionLink.organization_id == organization_id,
            QuestionLink.kind.in_(("VARIANT", "TRANSLATION")),
        )
    )
    found: dict[UUID, set[UUID]] = {}
    for child, ancestor in session.execute(select(ancestry.c.child, ancestry.c.ancestor)):
        found.setdefault(child, set()).add(ancestor)
    return found
