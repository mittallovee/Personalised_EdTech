"""How much each chapter and concept weighed in an exam's past papers, year by year (Q-04).

Counted from the bank index: published, not archived past-year questions of one exam. Each question
counts once for its chapter and once for its main concept. It is only as complete as the past
papers the coaching has put in its bank, which the screen says.
"""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import NotFound
from qbank.core.permissions import Action, require
from qbank.modules.search.models import BankRow
from qbank.modules.taxonomy.public import names_of


@dataclass(frozen=True, slots=True)
class Weight:
    """One chapter or concept: how many questions it had in each year. ``id`` is ``None`` for the
    questions that have no such label."""

    id: UUID | None
    name: str | None
    counts: dict[int, int]


@dataclass(frozen=True, slots=True)
class Trends:
    years: list[int]
    totals: dict[int, int]
    chapters: list[Weight]
    concepts: list[Weight]
    languages: list[str]
    language: str | None


def past_paper_trends(
    session: Session,
    principal: Principal,
    exam_id: UUID,
    *,
    subject_id: UUID | None,
    language: str | None,
) -> Trends:
    """A translation is a question of its own with the same labels, so one language is counted at
    a time: the one asked for, else English if there is any, else the most common."""
    require(principal, Action.CREATE_QUESTIONS)
    organization_id = principal.tenant_context.organization_id
    if organization_id is None:  # the permission check already refuses this
        raise NotFound("No such exam.")
    where = [
        BankRow.organization_id == organization_id,
        BankRow.has_published.is_(True),
        BankRow.is_archived.is_(False),
        BankRow.is_pyq.is_(True),
        BankRow.exam_id == exam_id,
        BankRow.exam_year.is_not(None),
    ]
    if subject_id is not None:
        where.append(BankRow.subject_id == subject_id)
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
    rows = session.execute(
        select(BankRow.exam_year, BankRow.chapter_id, BankRow.primary_concept_id, func.count())
        .where(*where)
        .group_by(BankRow.exam_year, BankRow.chapter_id, BankRow.primary_concept_id)
    ).all()

    totals: dict[int, int] = {}
    chapters: dict[UUID | None, dict[int, int]] = {}
    concepts: dict[UUID | None, dict[int, int]] = {}
    for found_year, chapter, concept, count in rows:
        year = int(found_year or 0)  # the query leaves out the questions with no year
        totals[year] = totals.get(year, 0) + count
        for found, key in ((chapters, chapter), (concepts, concept)):
            years = found.setdefault(key, {})
            years[year] = years.get(year, 0) + count
    names = names_of(session, {key for key in (*chapters, *concepts) if key is not None})

    def weights(found: dict[UUID | None, dict[int, int]]) -> list[Weight]:
        items = [
            Weight(key, names.get(key) if key is not None else None, counts)
            for key, counts in found.items()
        ]
        # The heaviest over all the years first; the unlabelled ones last.
        return sorted(
            items, key=lambda w: (w.id is None, -sum(w.counts.values()), w.name or "", str(w.id))
        )

    return Trends(
        years=sorted(totals),
        totals=totals,
        chapters=weights(chapters),
        concepts=weights(concepts),
        languages=sorted(languages),
        language=language,
    )
