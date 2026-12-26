"""M13 13e (A-08, ADR-0034). The syllabus part of a one-time copy to another coaching.

Source (publisher) names are never copied (M14-D6, owner answer 5); exams are.

``read_syllabus`` runs in a session scoped to the source coaching and returns plain values;
``write_syllabus`` runs in a session scoped to the target and makes (or finds, by name) each item
through the same services a person uses, as the target's Owner. Nothing written names the source.
"""

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import Conflict, NotFound, ValidationFailed
from qbank.modules.taxonomy.catalogue_service import EXAMS, create_item
from qbank.modules.taxonomy.catalogues import name_key
from qbank.modules.taxonomy.concepts import create_concept
from qbank.modules.taxonomy.links import add_link
from qbank.modules.taxonomy.links_schemas import CreateLink
from qbank.modules.taxonomy.models import (
    Concept,
    ConceptAlias,
    ConceptEdge,
    ConceptLabel,
    Exam,
    TaxonomyLabel,
    TaxonomyNode,
)
from qbank.modules.taxonomy.schemas import CreateConcept, CreateNode
from qbank.modules.taxonomy.service import create_node

DEPTH = ("CLASS", "SUBJECT", "CHAPTER", "TOPIC", "SUBTOPIC")
_SKIPPED = (Conflict, NotFound, ValidationFailed, ValidationError)


@dataclass(frozen=True, slots=True)
class NodeRow:
    id: UUID
    kind: str
    parent_id: UUID | None
    name: str
    sort_order: int
    labels: dict[str, str]


@dataclass(frozen=True, slots=True)
class ConceptRow:
    id: UUID
    subject_id: UUID
    name: str
    labels: dict[str, str]
    aliases: list[str]


@dataclass(frozen=True, slots=True)
class EdgeRow:
    prerequisite_id: UUID
    dependent_id: UUID
    reason: str


@dataclass(frozen=True, slots=True)
class ExamRow:
    id: UUID
    name: str
    short_code: str | None


@dataclass(frozen=True, slots=True)
class SyllabusSnapshot:
    """The active part of one coaching's syllabus, concepts and exams, as plain values."""

    nodes: list[NodeRow]
    concepts: list[ConceptRow]
    merged: dict[UUID, UUID]  # a merged concept -> the concept it was merged into
    edges: list[EdgeRow]
    exams: list[ExamRow]


@dataclass
class SyllabusMap:
    """Source id -> target id, for this run only (ADR-0034: never stored)."""

    nodes: dict[UUID, UUID] = field(default_factory=dict)
    concepts: dict[UUID, UUID] = field(default_factory=dict)
    exams: dict[UUID, UUID] = field(default_factory=dict)
    counts: dict[str, Counter[str]] = field(default_factory=dict)

    def concept(self, source_id: UUID, merged: dict[UUID, UUID]) -> UUID | None:
        """The target concept for a source concept, following merges to the survivor."""
        seen: set[UUID] = set()
        while source_id in merged and source_id not in seen:
            seen.add(source_id)
            source_id = merged[source_id]
        return self.concepts.get(source_id)


def _match(session: Session, kind: str, parent: UUID | None, key: str) -> UUID | None:
    """An item of this name in the same place of the target, active or not (a retired one is not
    revived: making a new one would fail on its name, so the item is skipped)."""
    if kind == "CONCEPT":
        row = session.execute(
            select(Concept.id, Concept.state).where(
                Concept.subject_id == parent, Concept.name_key == key
            )
        ).first()
    else:
        row = session.execute(
            select(TaxonomyNode.id, TaxonomyNode.state).where(
                TaxonomyNode.kind == kind,
                TaxonomyNode.parent_id == parent if parent else TaxonomyNode.parent_id.is_(None),
                TaxonomyNode.name_key == key,
            )
        ).first()
    if row is None:
        return None
    if row[1] != "ACTIVE":
        raise Conflict("The item is retired in the target.", code="ITEM_RETIRED")
    return row[0]


def _labels(session: Session, model: Any, column: Any) -> dict[UUID, dict[str, str]]:
    out: dict[UUID, dict[str, str]] = {}
    for owner, language, label in session.execute(select(column, model.language, model.label)):
        out.setdefault(owner, {})[language] = label
    return out


def read_syllabus(session: Session) -> SyllabusSnapshot:
    """Everything active in the session's coaching (row-level security scopes every query)."""
    node_labels = _labels(session, TaxonomyLabel, TaxonomyLabel.node_id)
    nodes = [
        NodeRow(n.id, n.kind, n.parent_id, n.name, n.sort_order, node_labels.get(n.id, {}))
        for n in session.scalars(
            select(TaxonomyNode).where(TaxonomyNode.state == "ACTIVE").order_by(TaxonomyNode.id)
        )
    ]
    concept_labels = _labels(session, ConceptLabel, ConceptLabel.concept_id)
    aliases: dict[UUID, list[str]] = {}
    for concept_id, alias in session.execute(
        select(ConceptAlias.concept_id, ConceptAlias.alias).order_by(ConceptAlias.alias_key)
    ):
        aliases.setdefault(concept_id, []).append(alias)
    concepts: list[ConceptRow] = []
    merged: dict[UUID, UUID] = {}
    for c in session.scalars(select(Concept).order_by(Concept.id)):
        if c.state == "MERGED" and c.merged_into_id is not None:
            merged[c.id] = c.merged_into_id
        elif c.state == "ACTIVE":
            concepts.append(
                ConceptRow(
                    c.id, c.subject_id, c.name, concept_labels.get(c.id, {}), aliases.get(c.id, [])
                )
            )
    edges = [
        EdgeRow(e.prerequisite_id, e.dependent_id, e.reason)
        for e in session.scalars(
            select(ConceptEdge).where(ConceptEdge.state == "APPROVED").order_by(ConceptEdge.id)
        )
    ]
    exams = [
        ExamRow(e.id, e.name, e.short_code)
        for e in session.scalars(select(Exam).where(Exam.state == "ACTIVE").order_by(Exam.id))
    ]
    return SyllabusSnapshot(nodes, concepts, merged, edges, exams)


def _each(
    session: Session, counts: Counter[str], make: Callable[[], tuple[UUID, bool] | None]
) -> UUID | None:
    """Run one item in its own savepoint: a refused item is counted and skipped, never fatal."""
    try:
        with session.begin_nested():
            done = make()
    except _SKIPPED:
        counts["skipped"] += 1
        return None
    if done is None:
        counts["skipped"] += 1
        return None
    target, created = done
    counts["created" if created else "already_there"] += 1
    return target


def write_syllabus(session: Session, actor: Principal, snap: SyllabusSnapshot) -> SyllabusMap:
    """Make or find every item in the actor's coaching; return the map and the counts."""
    out = SyllabusMap()

    counts = out.counts["nodes"] = Counter()
    for node in sorted(snap.nodes, key=lambda n: DEPTH.index(n.kind)):
        parent = out.nodes.get(node.parent_id) if node.parent_id else None
        if node.parent_id is not None and parent is None:
            counts["skipped"] += 1  # its parent was not copied
            continue

        def make_node(node: NodeRow = node, parent: UUID | None = parent) -> tuple[UUID, bool]:
            found = _match(session, node.kind, parent, name_key(node.name))
            if found is not None:
                return found, False
            body = CreateNode.model_validate(
                {
                    "kind": node.kind,
                    "parent_id": parent,
                    "name": node.name,
                    "labels": node.labels,
                    "sort_order": node.sort_order,
                }
            )
            made = create_node(session, actor, body, idempotency_key=None, request_id=None)
            return made.id, True

        target = _each(session, counts, make_node)
        if target is not None:
            out.nodes[node.id] = target

    counts = out.counts["concepts"] = Counter()
    for concept in snap.concepts:
        subject = out.nodes.get(concept.subject_id)
        if subject is None:
            counts["skipped"] += 1
            continue

        def make_concept(c: ConceptRow = concept, subject: UUID = subject) -> tuple[UUID, bool]:
            found = _match(session, "CONCEPT", subject, name_key(c.name))
            if found is not None:
                return found, False
            fields = {"subject_id": subject, "name": c.name, "labels": c.labels}
            try:
                with session.begin_nested():
                    body = CreateConcept.model_validate({**fields, "aliases": c.aliases})
                    made = create_concept(
                        session, actor, body, idempotency_key=None, request_id=None
                    )
            except Conflict:  # an alias is another concept's name there: copy it without aliases
                body = CreateConcept.model_validate(fields)
                made = create_concept(session, actor, body, idempotency_key=None, request_id=None)
            return made.id, True

        target = _each(session, counts, make_concept)
        if target is not None:
            out.concepts[concept.id] = target

    counts = out.counts["links"] = Counter()
    for edge in snap.edges:
        first = out.concept(edge.prerequisite_id, snap.merged)
        then = out.concept(edge.dependent_id, snap.merged)
        if first is None or then is None or first == then:
            counts["skipped"] += 1
            continue

        def make_link(e: EdgeRow = edge, a: UUID = first, b: UUID = then) -> tuple[UUID, bool]:
            try:
                with session.begin_nested():
                    body = CreateLink(prerequisite_id=a, dependent_id=b, reason=e.reason)
                    return add_link(
                        session, actor, body, idempotency_key=None, request_id=None
                    ).id, True
            except Conflict as exc:
                if exc.code != "CONCEPT_LINK_EXISTS":
                    raise
                return a, False

        _each(session, counts, make_link)

    counts = out.counts["exams"] = Counter()
    for exam in snap.exams:

        def make_exam(e: ExamRow = exam) -> tuple[UUID, bool]:
            found = session.scalar(select(Exam.id).where(Exam.name_key == name_key(e.name)))
            if found is not None:
                return found, False
            values = {"name": e.name, "short_code": e.short_code}
            made = create_item(session, actor, EXAMS, values, idempotency_key=None, request_id=None)
            return made.id, True

        target = _each(session, counts, make_exam)
        if target is not None:
            out.exams[exam.id] = target

    return out
