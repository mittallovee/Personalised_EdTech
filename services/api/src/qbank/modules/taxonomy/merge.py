"""Merging one concept into another by redirect (M10 10c, C-09, ADR-0030).

Y is merged into X. Y keeps its row and id (so nothing that stored it breaks) and becomes
``MERGED``, pointing at X. Y's name and aliases become X's aliases, its links move to X, and
saved question versions are never touched. Everything happens in one transaction under the
syllabus, link and subject locks; the preview runs the very same steps inside a savepoint and
rolls them back, so what it shows (including "this would make a loop") is what a merge would do.
"""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import Conflict, NotFound, ValidationFailed
from qbank.core.etag import require_if_match
from qbank.core.permissions import Action, require
from qbank.modules.audit.public import record_event
from qbank.modules.search.public import count_tagged_with
from qbank.modules.taxonomy.concepts import lock_subject, refuse_if_merged
from qbank.modules.taxonomy.links import _save as save_links
from qbank.modules.taxonomy.links import refuse_loop
from qbank.modules.taxonomy.links_schemas import MergeReport
from qbank.modules.taxonomy.locks import lock_concept_links, lock_syllabus_for_change
from qbank.modules.taxonomy.models import Concept, ConceptAlias, ConceptEdge

MAX_ALIASES = 10  # as for a concept edited by hand (schemas.Aliases)
_STRENGTH = {"REJECTED": 0, "PROPOSED": 1, "APPROVED": 2}


class _PreviewOnly(Exception):
    """Raised inside the savepoint of a preview, to roll it back."""


def _lock_both(session: Session, source_id: UUID, target_id: UUID) -> tuple[Concept, Concept]:
    """Both concepts, row-locked in id order so two merges cannot wait for each other."""
    found = {
        c.id: c
        for c in session.scalars(
            select(Concept)
            .where(Concept.id.in_([source_id, target_id]))
            .order_by(Concept.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    }
    if source_id not in found or target_id not in found:
        raise NotFound("No such concept.")
    return found[source_id], found[target_id]


def _check_allowed(source: Concept, target: Concept) -> None:
    if source.id == target.id:
        raise ValidationFailed("A concept cannot be merged into itself.", code="CONCEPT_MERGE_SELF")
    if source.subject_id != target.subject_id:
        raise ValidationFailed(
            "Only concepts of the same subject can be merged. Link them instead.",
            code="CONCEPT_MERGE_SUBJECT",
        )
    refuse_if_merged(source)
    refuse_if_merged(target)
    if source.state != "ACTIVE" or target.state != "ACTIVE":
        raise Conflict(
            "Both concepts must be active (not retired) to merge.", code="CONCEPT_NOT_ACTIVE"
        )


def _move_aliases(session: Session, source: Concept, target: Concept) -> list[str]:
    """Y's name and aliases become X's aliases (nothing else in the subject can hold them: names
    and aliases of a subject are all different). Returns what was added."""
    aliases = list(
        session.scalars(select(ConceptAlias).where(ConceptAlias.concept_id == source.id))
    )
    held = session.scalar(
        select(func.count()).select_from(ConceptAlias).where(ConceptAlias.concept_id == target.id)
    )
    if (held or 0) + len(aliases) + 1 > MAX_ALIASES:
        raise Conflict(
            f"The merged concept would have more than {MAX_ALIASES} aliases. Remove some first.",
            code="CONCEPT_MERGE_ALIASES",
        )
    added = [source.name, *(a.alias for a in aliases)]
    # A bulk update, because an alias's key includes the concept it names.
    session.execute(
        update(ConceptAlias)
        .where(ConceptAlias.concept_id == source.id)
        .values(concept_id=target.id)
        .execution_options(synchronize_session=False)
    )
    session.add(
        ConceptAlias(
            organization_id=source.organization_id,
            concept_id=target.id,
            subject_id=source.subject_id,
            alias=source.name,
            alias_key=source.name_key,
        )
    )
    session.flush()
    return added


def _move_links(
    session: Session, principal: Principal, source: Concept, target: Concept
) -> tuple[int, int]:
    """Y's links now belong to X. A link that would join X to itself, or repeat a pair X already
    has, is dropped (marked rejected, left on Y; links are never deleted); the stronger of two
    copies of a pair wins. A move that would make a loop refuses the whole merge."""
    moved = dropped = 0
    edges = session.scalars(
        select(ConceptEdge)
        .where((ConceptEdge.prerequisite_id == source.id) | (ConceptEdge.dependent_id == source.id))
        .order_by(ConceptEdge.created_at, ConceptEdge.id)
        .with_for_update()
    ).all()
    for edge in edges:
        before = target.id if edge.prerequisite_id == source.id else edge.prerequisite_id
        after = target.id if edge.dependent_id == source.id else edge.dependent_id
        twin = session.scalars(
            select(ConceptEdge).where(
                ConceptEdge.prerequisite_id == before, ConceptEdge.dependent_id == after
            )
        ).first()
        if before == after or twin is not None:
            if twin is not None and _STRENGTH[edge.state] > _STRENGTH[twin.state]:
                _strengthen(twin, edge)
            if edge.state != "REJECTED":
                _drop(edge, principal)
            dropped += 1
        else:
            if edge.state == "APPROVED":  # say which loop, before the database says "a loop"
                refuse_loop(
                    session, before, after, what="Merging would make a loop of prerequisites"
                )
            edge.prerequisite_id, edge.dependent_id = before, after
            edge.revision += 1
            edge.updated_at = datetime.now(UTC)
            moved += 1
        save_links(session)  # a loop or a limit is refused here, with its plain sentence
    return moved, dropped


def _strengthen(twin: ConceptEdge, edge: ConceptEdge) -> None:
    """The copy that stays takes the decision of the stronger copy (approved beats proposed beats
    rejected), with who proposed it and why."""
    twin.state, twin.source, twin.reason = edge.state, edge.source, edge.reason
    twin.decided_by, twin.decided_at = edge.decided_by, edge.decided_at
    twin.revision += 1
    twin.updated_at = datetime.now(UTC)


def _drop(edge: ConceptEdge, principal: Principal) -> None:
    edge.state = "REJECTED"
    edge.decided_by = principal.user_id
    edge.decided_at = datetime.now(UTC)
    edge.revision += 1
    edge.updated_at = datetime.now(UTC)


def _merge(session: Session, principal: Principal, source: Concept, target: Concept) -> MergeReport:
    tagged = count_tagged_with(session, {source.id})
    added = _move_aliases(session, source, target)
    # Earlier merges into Y now point at X, so a redirect never has two steps.
    again = session.scalars(select(Concept).where(Concept.merged_into_id == source.id)).all()
    for older in again:
        older.merged_into_id = target.id
    session.flush()
    moved, dropped = _move_links(session, principal, source, target)
    source.state = "MERGED"
    source.merged_into_id = target.id
    source.revision += 1
    source.updated_at = datetime.now(UTC)
    session.flush()
    return MergeReport(
        source_id=source.id,
        source_name=source.name,
        target_id=target.id,
        target_name=target.name,
        aliases_added=added,
        links_moved=moved,
        links_dropped=dropped,
        redirected_before=len(again),
        questions_tagged=tagged,
    )


def _begin(
    session: Session, principal: Principal, source_id: UUID, target_id: UUID
) -> tuple[Concept, Concept]:
    require(principal, Action.MANAGE_CATALOGUES)
    lock_syllabus_for_change(session, principal)
    organization_id = principal.tenant_context.organization_id
    if organization_id is None:  # the permission check already refuses this
        raise NotFound("No such concept.")
    lock_concept_links(session, organization_id)
    first = session.get(Concept, source_id)
    if first is None:
        raise NotFound("No such concept.")
    lock_subject(session, first.subject_id)
    source, target = _lock_both(session, source_id, target_id)
    _check_allowed(source, target)
    return source, target


def preview_merge(
    session: Session, principal: Principal, source_id: UUID, target_id: UUID
) -> MergeReport:
    """What merging would do, worked out by doing it and undoing it."""
    source, target = _begin(session, principal, source_id, target_id)
    report: MergeReport | None = None
    try:
        with session.begin_nested():
            report = _merge(session, principal, source, target)
            raise _PreviewOnly
    except _PreviewOnly:
        pass
    if report is None:  # cannot happen: the only way out of the block is the exception above
        raise RuntimeError("the preview produced no report")
    return report


def merge_concept(
    session: Session,
    principal: Principal,
    source_id: UUID,
    target_id: UUID,
    *,
    if_match: str | None,
    request_id: str | None,
) -> tuple[Concept, MergeReport]:
    source, target = _begin(session, principal, source_id, target_id)
    require_if_match(if_match, source.revision)
    before = {"state": source.state, "name": source.name}
    report = _merge(session, principal, source, target)
    record_event(
        session,
        action="CONCEPT_MERGED",
        entity_type="concept",
        entity_id=source.id,
        organization_id=source.organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.acting_organization_id is not None,
        request_id=request_id,
        before=before,
        after={
            "state": "MERGED",
            "merged_into_id": str(target.id),
            **report.model_dump(mode="json"),
        },
    )
    return source, report
