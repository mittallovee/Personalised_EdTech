"""M13 13e (A-08, ADR-0034, M13-D5 to D9). The copy engine: a plain function, no web in it.

Each step reads from the source in a transaction scoped to the source coaching, then writes into
the target in a transaction scoped to the target, as the target's Owner. The maps from source ids
to new ids live only in this function: nothing in the target remembers where a copy came from.
The batch job, the approvals and the flag come in 13f.
"""

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from uuid import UUID

from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.db import Database
from qbank.core.errors import Conflict, ValidationFailed
from qbank.core.storage import Storage
from qbank.core.tenancy import TenantContext, apply_tenant_context
from qbank.modules.identity.public import principal_for
from qbank.modules.organizations.public import active_owner
from qbank.modules.questions.public import (
    EVERYTHING,
    CopyScope,
    DraftRun,
    read_published,
    write_drafts,
)
from qbank.modules.taxonomy.public import (
    SyllabusMap,
    SyllabusSnapshot,
    read_syllabus,
    write_syllabus,
)

CHUNK = 200  # questions per pair of transactions (M13-D7)


@dataclass
class CopyReport:
    """What one copy did, as counts only (no names, no ids)."""

    syllabus: dict[str, Counter[str]] = field(default_factory=dict)
    questions: Counter[str] = field(default_factory=Counter)


def target_owner(session: Session, target: UUID) -> Principal:
    """The target's active Owner, who becomes the author of every copied item (M13-D8)."""
    user = active_owner(session, target)
    if user is None:
        raise Conflict("The target coaching has no active Owner.", code="COPY_NO_OWNER")
    apply_tenant_context(session, TenantContext(organization_id=target, user_id=user))
    actor = principal_for(session, user)
    if actor is None or actor.organization_id != target or actor.role != "OWNER":
        raise Conflict("The target coaching has no active Owner.", code="COPY_NO_OWNER")
    return actor


def narrow(snapshot: SyllabusSnapshot, scope: CopyScope) -> SyllabusSnapshot:
    """The part of the syllabus a scoped copy needs (M14-D6): each chosen subject or chapter, the
    items above it and below it, the concepts of the subjects kept, and their links. Exams stay."""
    if not scope.places:
        return snapshot
    parent = {node.id: node.parent_id for node in snapshot.nodes}

    def line(node: UUID | None) -> list[UUID]:
        seen: list[UUID] = []
        while node is not None and node not in seen:
            seen.append(node)
            node = parent.get(node)
        return seen

    keep = {
        node.id
        for node in snapshot.nodes
        if scope.places & set(line(node.id))  # the place itself or anything below it
    }
    for place in scope.places:
        keep |= set(line(place))  # and everything above it
    nodes = [node for node in snapshot.nodes if node.id in keep]
    concepts = [c for c in snapshot.concepts if c.subject_id in keep]
    kept = {c.id for c in concepts}
    edges = [e for e in snapshot.edges if {e.prerequisite_id, e.dependent_id} <= kept]
    merged = {old: new for old, new in snapshot.merged.items() if new in kept}
    return replace(snapshot, nodes=nodes, concepts=concepts, edges=edges, merged=merged)


def copy_dataset(
    database: Database,
    storage: Storage,
    *,
    source: UUID,
    target: UUID,
    chunk: int = CHUNK,
    batch: UUID | None = None,
    note: str = "",
    scope: CopyScope = EVERYTHING,
    progress: Callable[[str], None] | None = None,
) -> CopyReport:
    """Copy the source's published dataset into the target as drafts; return the counts."""
    if source == target:
        raise ValidationFailed("A coaching cannot be copied into itself.", code="COPY_SAME")
    report = CopyReport()

    with database.transaction(TenantContext(organization_id=source)) as session:
        snapshot = narrow(read_syllabus(session), scope)
    with database.transaction(TenantContext(organization_id=target)) as session:
        mapped: SyllabusMap = write_syllabus(session, target_owner(session, target), snapshot)
    report.syllabus = mapped.counts

    lists = {"node": mapped.nodes, "exam": mapped.exams}

    def remap(kind: str, source_id: UUID) -> UUID | None:
        if kind == "concept":
            return mapped.concept(source_id, snapshot.merged)
        return lists[kind].get(source_id)

    run = DraftRun()
    after: UUID | None = None
    while True:
        with database.transaction(TenantContext(organization_id=source)) as session:
            found = read_published(session, storage, after=after, limit=chunk, scope=scope)
        if not found.questions:
            break
        with database.transaction(TenantContext(organization_id=target)) as session:
            actor = target_owner(session, target)
            write_drafts(session, actor, storage, found, remap, run, batch=batch, note=note)
        after = found.last
        if progress:
            progress(f"questions {run.counts['questions_copied']}")
    report.questions = run.counts
    return report
