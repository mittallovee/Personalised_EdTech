"""Public interface of the taxonomy module: what other modules may ask about the lists.

A question's metadata points at syllabus items, concepts, exams and sources. The questions module
asks here what each id is, and never reads these tables itself.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import Conflict
from qbank.modules.taxonomy import catalogue_service
from qbank.modules.taxonomy.catalogues import BLOOM_LEVELS, LANGUAGES
from qbank.modules.taxonomy.catalogues import name_key as name_key
from qbank.modules.taxonomy.concepts import create_concept as create_concept
from qbank.modules.taxonomy.models import Concept, ConceptAlias, Exam, Source, TaxonomyNode
from qbank.modules.taxonomy.schemas import CreateConcept as CreateConcept
from qbank.modules.taxonomy.schemas import CreateExam, CreateSource
from qbank.modules.taxonomy.schemas import CreateNode as CreateNode
from qbank.modules.taxonomy.service import create_node as create_node


def active_node(session: Session, org_id: UUID, node_id: UUID, kind: str) -> bool:
    """Check a saved parent before using it on an owner connection."""
    found = session.scalar(
        select(TaxonomyNode.id).where(
            TaxonomyNode.organization_id == org_id,
            TaxonomyNode.id == node_id,
            TaxonomyNode.kind == kind,
            TaxonomyNode.state == "ACTIVE",
        )
    )
    return found is not None


def catalogue_match(
    session: Session, org_id: UUID, kind: str, parent_id: UUID | None, key: str
) -> UUID | None:
    """Resolve a sibling for imports. Scope even owner connections to one coaching."""
    if kind == "CONCEPT":
        row = session.execute(
            select(Concept.id, Concept.state).where(
                Concept.organization_id == org_id,
                Concept.subject_id == parent_id,
                Concept.name_key == key,
            )
        ).first()
        if row is None and session.scalar(
            select(ConceptAlias.concept_id).where(
                ConceptAlias.organization_id == org_id,
                ConceptAlias.subject_id == parent_id,
                ConceptAlias.alias_key == key,
            )
        ):
            raise Conflict("Name already used as an alias.", code="DUPLICATE_NAME")
    else:
        row = session.execute(
            select(TaxonomyNode.id, TaxonomyNode.state).where(
                TaxonomyNode.organization_id == org_id,
                TaxonomyNode.kind == kind,
                TaxonomyNode.parent_id == parent_id,
                TaxonomyNode.name_key == key,
            )
        ).first()
    if row is None:
        return None
    if row[1] != "ACTIVE":
        raise Conflict("Catalogue item is retired.", code="ITEM_RETIRED")
    return row[0]


@dataclass(frozen=True, slots=True)
class CatalogueRef:
    """What an id stands for in this coaching.

    ``kind`` is the syllabus kind (CLASS, SUBJECT, CHAPTER, TOPIC, SUBTOPIC) or CONCEPT, EXAM or
    SOURCE. ``parent_id`` is the syllabus parent; ``subject_id`` is a concept's subject.
    ``state`` is ACTIVE or DEPRECATED (retired).
    """

    kind: str
    parent_id: UUID | None
    subject_id: UUID | None
    state: str
    merged_into_id: UUID | None = None  # a MERGED concept: the one to use instead


def look_up(session: Session, ids: Iterable[UUID]) -> dict[UUID, CatalogueRef]:
    """What each of ``ids`` is. Ids that are not in the caller's coaching are left out (row-level
    security hides other coachings' rows), so "missing" covers both "no such id" and "not yours"."""
    wanted = set(ids)
    found: dict[UUID, CatalogueRef] = {}
    if not wanted:
        return found
    for node in session.scalars(select(TaxonomyNode).where(TaxonomyNode.id.in_(wanted))):
        found[node.id] = CatalogueRef(node.kind, node.parent_id, None, node.state)
    for concept in session.scalars(select(Concept).where(Concept.id.in_(wanted))):
        found[concept.id] = CatalogueRef(
            "CONCEPT", None, concept.subject_id, concept.state, concept.merged_into_id
        )
    for exam in session.scalars(select(Exam).where(Exam.id.in_(wanted))):
        found[exam.id] = CatalogueRef("EXAM", None, None, exam.state)
    for source in session.scalars(select(Source).where(Source.id.in_(wanted))):
        found[source.id] = CatalogueRef("SOURCE", None, None, source.state)
    return found


def with_merged(session: Session, concept_ids: Iterable[UUID]) -> set[UUID]:
    """``concept_ids`` widened for reading (C-09): each concept that was merged into another is
    replaced by that one, and every concept merged into any of them is added. Asking for X finds
    what was tagged with X or with anything merged into X; asking for a merged Y finds the same.
    Redirects are one step deep (the merge keeps them so), so one look-up each way is enough."""
    wanted = set(concept_ids)
    if not wanted:
        return wanted
    roots = set(wanted)
    for concept in session.scalars(select(Concept).where(Concept.id.in_(wanted))):
        if concept.merged_into_id is not None:
            roots.discard(concept.id)
            roots.add(concept.merged_into_id)
    found = roots | wanted
    found.update(session.scalars(select(Concept.id).where(Concept.merged_into_id.in_(roots))))
    return found


def redirects(session: Session, concept_ids: Iterable[UUID]) -> dict[UUID, UUID]:
    """For each of ``concept_ids`` that was merged into another concept, the one to use instead."""
    wanted = set(concept_ids)
    if not wanted:
        return {}
    rows = session.execute(
        select(Concept.id, Concept.merged_into_id).where(
            Concept.id.in_(wanted), Concept.merged_into_id.is_not(None)
        )
    )
    return {concept_id: target for concept_id, target in rows if target is not None}


def names_of(session: Session, ids: Iterable[UUID]) -> dict[UUID, str]:
    """The English name of each of ``ids`` that is in the caller's coaching (others are left out),
    for a record that must keep how an item was called on a given day."""
    wanted = set(ids)
    names: dict[UUID, str] = {}
    if not wanted:
        return names
    for node in session.scalars(select(TaxonomyNode).where(TaxonomyNode.id.in_(wanted))):
        names[node.id] = node.name
    for concept in session.scalars(select(Concept).where(Concept.id.in_(wanted))):
        names[concept.id] = concept.name
    for exam in session.scalars(select(Exam).where(Exam.id.in_(wanted))):
        names[exam.id] = exam.name
    for source in session.scalars(select(Source).where(Source.id.in_(wanted))):
        names[source.id] = source.name
    return names


def language_names() -> dict[str, str]:
    """The question languages (tag to English name), the same for every coaching."""
    return {language.tag: language.english_name for language in LANGUAGES}


@dataclass(frozen=True, slots=True)
class SyllabusItem:
    id: UUID
    name: str
    parent_id: UUID | None = None  # a topic's chapter; None for a chapter or a concept


@dataclass(frozen=True, slots=True)
class SubjectSyllabus:
    """The active chapters, topics and concepts under one subject, for the AI to choose from."""

    chapters: list[SyllabusItem]
    topics: list[SyllabusItem]
    concepts: list[SyllabusItem]


def syllabus_of(session: Session, subject_id: UUID) -> SubjectSyllabus | None:
    """The choices under ``subject_id``, or ``None`` when it is not an active subject of the
    caller's coaching. Retired items are left out. Ordered as the syllabus screens order them."""
    subject = session.get(TaxonomyNode, subject_id)
    if subject is None or subject.kind != "SUBJECT" or subject.state != "ACTIVE":
        return None
    nodes = list(
        session.scalars(
            select(TaxonomyNode)
            .where(TaxonomyNode.parent_id == subject_id, TaxonomyNode.state == "ACTIVE")
            .order_by(TaxonomyNode.sort_order, TaxonomyNode.name)
        )
    )
    chapters = [SyllabusItem(node.id, node.name) for node in nodes if node.kind == "CHAPTER"]
    chapter_ids = {item.id for item in chapters}
    topics = [
        SyllabusItem(node.id, node.name, node.parent_id)
        for node in session.scalars(
            select(TaxonomyNode)
            .where(
                TaxonomyNode.parent_id.in_(chapter_ids),
                TaxonomyNode.kind == "TOPIC",
                TaxonomyNode.state == "ACTIVE",
            )
            .order_by(TaxonomyNode.sort_order, TaxonomyNode.name)
        )
    ]
    concepts = [
        SyllabusItem(concept.id, concept.name)
        for concept in session.scalars(
            select(Concept)
            .where(Concept.subject_id == subject_id, Concept.state == "ACTIVE")
            .order_by(Concept.name)
        )
    ]
    return SubjectSyllabus(chapters, topics, concepts)


def bloom_keys() -> tuple[str, ...]:
    """The Bloom levels a question may carry, from lowest to highest."""
    return tuple(level.key for level in BLOOM_LEVELS)


# M13 13e (A-08, ADR-0034): the syllabus part of a one-time copy to another coaching.
from qbank.modules.taxonomy.copy import SyllabusMap as SyllabusMap  # noqa: E402
from qbank.modules.taxonomy.copy import SyllabusSnapshot as SyllabusSnapshot  # noqa: E402
from qbank.modules.taxonomy.copy import read_syllabus as read_syllabus  # noqa: E402
from qbank.modules.taxonomy.copy import write_syllabus as write_syllabus  # noqa: E402


def find_exam(session: Session, principal: Principal, name: str) -> UUID | None:
    """M16 16b. The coaching's exam of this name (compared like the screen does), if it has one."""
    body = CreateExam.model_validate({"name": name})
    found: UUID | None = session.scalar(
        select(Exam.id).where(
            Exam.organization_id == principal.organization_id, Exam.name_key == name_key(body.name)
        )
    )
    return found


def find_or_add_exam(
    session: Session, principal: Principal, name: str, short_code: str | None = None
) -> UUID:
    """M16 16b. The coaching's exam of this name (compared like the screen does), or a new one.
    A retired exam is used as it is: retiring hides it from new choices, not from old questions."""
    body = CreateExam.model_validate({"name": name, "short_code": short_code})
    found = find_exam(session, principal, body.name)
    if found is not None:
        return found
    exam = catalogue_service.create_item(
        session,
        principal,
        catalogue_service.EXAMS,
        body.model_dump(),
        idempotency_key=None,
        request_id=None,
    )
    exam_id: UUID = exam.id
    return exam_id


def find_or_add_source(session: Session, principal: Principal, kind: str, name: str) -> UUID:
    """M16 16b. The coaching's source of this kind and name, or a new one (C-13)."""
    body = CreateSource.model_validate({"kind": kind, "name": name})
    found = session.scalar(
        select(Source.id).where(
            Source.organization_id == principal.organization_id,
            Source.kind == body.kind,
            Source.name_key == name_key(body.name),
        )
    )
    if found is not None:
        return found
    source = catalogue_service.create_item(
        session,
        principal,
        catalogue_service.SOURCES,
        body.model_dump(),
        idempotency_key=None,
        request_id=None,
    )
    source_id: UUID = source.id
    return source_id
