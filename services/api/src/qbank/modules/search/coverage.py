"""Where the bank is thin (Q-02): published questions of one subject by concept, difficulty and
format.

Every active concept is listed, so one with no question shows as zero rather than being absent.
Counted from the bank index, by main concept, one language at a time (a translation is a question of
its own).
"""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import NotFound
from qbank.core.permissions import Action, require
from qbank.modules.search.models import BankRow
from qbank.modules.taxonomy.public import syllabus_of


@dataclass(frozen=True, slots=True)
class Cell:
    concept_id: UUID
    difficulty: int | None
    question_type: str | None
    questions: int


@dataclass(frozen=True, slots=True)
class Coverage:
    concepts: list[tuple[UUID, str]]
    cells: list[Cell]
    languages: list[str]
    language: str | None


def coverage(
    session: Session, principal: Principal, subject_id: UUID, *, language: str | None
) -> Coverage:
    require(principal, Action.CREATE_QUESTIONS)
    organization_id = principal.tenant_context.organization_id
    syllabus = syllabus_of(session, subject_id)
    if organization_id is None or syllabus is None:
        raise NotFound("No such subject.")
    where = [
        BankRow.organization_id == organization_id,
        BankRow.has_published.is_(True),
        BankRow.is_archived.is_(False),
        BankRow.subject_id == subject_id,
    ]
    by_language = session.execute(
        select(BankRow.language, func.count())
        .where(*where, BankRow.language.is_not(None))
        .group_by(BankRow.language)
        .order_by(func.count().desc(), BankRow.language)
    ).all()
    languages = [str(row[0]) for row in by_language]
    if language is None and languages:
        language = "en" if "en" in languages else languages[0]
    if language is not None:
        where.append(BankRow.language == language.lower())
    found = session.execute(
        select(BankRow.primary_concept_id, BankRow.difficulty, BankRow.question_type, func.count())
        .where(*where, BankRow.primary_concept_id.is_not(None))
        .group_by(BankRow.primary_concept_id, BankRow.difficulty, BankRow.question_type)
    ).all()
    concepts = [(item.id, item.name) for item in syllabus.concepts]
    listed = {concept_id for concept_id, _ in concepts}
    cells = [
        Cell(concept_id, difficulty, question_type, count)
        for concept_id, difficulty, question_type, count in found
        if concept_id is not None and concept_id in listed
    ]
    return Coverage(concepts, cells, sorted(languages), language)
