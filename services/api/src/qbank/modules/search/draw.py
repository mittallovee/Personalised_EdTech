"""M14 14i. Draw published questions for a paper: one per family; the same seed, the same draw."""

from dataclasses import dataclass, field
from uuid import UUID

from sqlalchemy import ColumnElement, Text, cast, func, literal, select
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import NotFound
from qbank.modules.search.models import BankRow
from qbank.modules.search.service import _readable


@dataclass(frozen=True, slots=True)
class DrawSpec:
    per_type: dict[str, int]  # question type -> how many, in the order of the paper
    seed: int
    subject_ids: tuple[UUID, ...] = ()
    chapter_ids: tuple[UUID, ...] = ()
    difficulty_min: int | None = None
    difficulty_max: int | None = None
    language: str | None = None
    leave_out: tuple[UUID, ...] = ()  # masters not to draw again (swap)


@dataclass(frozen=True, slots=True)
class Drawn:
    master_id: UUID
    code: str
    question_type: str
    family_id: UUID


@dataclass(slots=True)
class Draw:
    """Per type, the wanted number and some spare, in drawing order. The caller keeps the first
    ones it can use (for example, that print), so one unusable question never sinks a paper."""

    picks: dict[str, list[Drawn]] = field(default_factory=dict)


def _conditions(
    principal: Principal, spec: DrawSpec, question_type: str
) -> list[ColumnElement[bool]]:
    organization_id = principal.tenant_context.organization_id
    if organization_id is None:
        raise NotFound("No such question.")
    found: list[ColumnElement[bool]] = [
        BankRow.organization_id == organization_id,
        _readable(principal),
        BankRow.state == "PUBLISHED",
        BankRow.is_archived.is_(False),
        BankRow.question_type == question_type,
    ]
    if spec.subject_ids:
        found.append(BankRow.subject_id.in_(spec.subject_ids))
    if spec.chapter_ids:
        found.append(BankRow.chapter_id.in_(spec.chapter_ids))
    if spec.difficulty_min is not None:
        found.append(BankRow.difficulty >= spec.difficulty_min)
    if spec.difficulty_max is not None:
        found.append(BankRow.difficulty <= spec.difficulty_max)
    if spec.language:
        found.append(BankRow.language == spec.language.lower())
    if spec.leave_out:
        found.append(BankRow.master_id.not_in(spec.leave_out))
    return found


def draw_questions(session: Session, principal: Principal, spec: DrawSpec) -> Draw:
    """One question per family (any member of it, chosen by the seed). Random order is a hash of
    the seed and the id, so it repeats exactly and needs no state."""
    result = Draw()
    for question_type, wanted in spec.per_type.items():
        family = func.coalesce(BankRow.family_root_id, BankRow.master_id)
        within = func.md5(literal(f"{spec.seed}:in:") + cast(BankRow.master_id, Text))
        ranked = (
            select(
                BankRow.master_id,
                BankRow.code,
                family.label("family"),
                func.row_number().over(partition_by=family, order_by=within).label("rank"),
            )
            .where(*_conditions(principal, spec, question_type))
            .subquery()
        )
        across = func.md5(literal(f"{spec.seed}:out:") + cast(ranked.c.family, Text))
        rows = session.execute(
            select(ranked.c.master_id, ranked.c.code, ranked.c.family)
            .where(ranked.c.rank == 1)
            .order_by(across, ranked.c.master_id)
            .limit(wanted * 3 + 10)
        ).all()
        result.picks[question_type] = [
            Drawn(r.master_id, r.code, question_type, r.family) for r in rows
        ]
    return result


# --- M15 15a: drawing by chapter, for a paper made from a pattern -----------------------------


@dataclass(frozen=True, slots=True)
class ChapterDrawSpec:
    """Published questions of one type over some chapters, up to ``per_chapter`` from each."""

    question_type: str
    chapter_ids: tuple[UUID, ...]
    per_chapter: int
    seed: int
    difficulty_min: int | None = None
    difficulty_max: int | None = None
    language: str | None = None
    leave_out: tuple[UUID, ...] = ()
    only: tuple[UUID, ...] | None = None  # when given, only these masters (a source filter)


@dataclass(frozen=True, slots=True)
class ChapterDrawn:
    master_id: UUID
    code: str
    question_type: str
    chapter_id: UUID
    family_id: UUID
    difficulty: int | None


def _chapter_conditions(
    principal: Principal,
    *,
    chapter_ids: tuple[UUID, ...],
    question_types: tuple[str, ...],
    difficulty_min: int | None,
    difficulty_max: int | None,
    language: str | None,
    leave_out: tuple[UUID, ...],
    only: tuple[UUID, ...] | None,
) -> list[ColumnElement[bool]]:
    organization_id = principal.tenant_context.organization_id
    if organization_id is None:
        raise NotFound("No such question.")
    found: list[ColumnElement[bool]] = [
        BankRow.organization_id == organization_id,
        _readable(principal),
        BankRow.state == "PUBLISHED",
        BankRow.is_archived.is_(False),
        BankRow.question_type.in_(question_types),
        BankRow.chapter_id.in_(chapter_ids),
    ]
    if difficulty_min is not None:
        found.append(BankRow.difficulty >= difficulty_min)
    if difficulty_max is not None:
        found.append(BankRow.difficulty <= difficulty_max)
    if language:
        found.append(BankRow.language == language.lower())
    if leave_out:
        found.append(BankRow.master_id.not_in(leave_out))
    if only is not None:
        found.append(BankRow.master_id.in_(only))
    return found


def draw_by_chapter(
    session: Session, principal: Principal, spec: ChapterDrawSpec
) -> dict[UUID, list[ChapterDrawn]]:
    """Per chapter, in a seeded order that repeats exactly: one question per family, at most
    ``per_chapter`` of them. A chapter with none is left out of the result."""
    if not spec.chapter_ids or spec.per_chapter <= 0:
        return {}
    family = func.coalesce(BankRow.family_root_id, BankRow.master_id)
    within = func.md5(literal(f"{spec.seed}:in:") + cast(BankRow.master_id, Text))
    conditions = _chapter_conditions(
        principal,
        chapter_ids=spec.chapter_ids,
        question_types=(spec.question_type,),
        difficulty_min=spec.difficulty_min,
        difficulty_max=spec.difficulty_max,
        language=spec.language,
        leave_out=spec.leave_out,
        only=spec.only,
    )
    one_each = (
        select(
            BankRow.master_id,
            BankRow.code,
            BankRow.chapter_id,
            BankRow.difficulty,
            family.label("family"),
            func.row_number().over(partition_by=family, order_by=within).label("rank"),
        )
        .where(*conditions)
        .subquery()
    )
    across = func.md5(literal(f"{spec.seed}:out:") + cast(one_each.c.family, Text))
    numbered = (
        select(
            one_each,
            func.row_number()
            .over(partition_by=one_each.c.chapter_id, order_by=(across, one_each.c.master_id))
            .label("place"),
        )
        .where(one_each.c.rank == 1)
        .subquery()
    )
    rows = session.execute(
        select(numbered)
        .where(numbered.c.place <= spec.per_chapter)
        .order_by(numbered.c.chapter_id, numbered.c.place)
    ).all()
    found: dict[UUID, list[ChapterDrawn]] = {}
    for r in rows:
        found.setdefault(r.chapter_id, []).append(
            ChapterDrawn(
                r.master_id, r.code, spec.question_type, r.chapter_id, r.family, r.difficulty
            )
        )
    return found


def chapter_counts(
    session: Session,
    principal: Principal,
    *,
    chapter_ids: tuple[UUID, ...],
    question_types: tuple[str, ...],
    only: tuple[UUID, ...] | None = None,
) -> dict[UUID, int]:
    """How many question families each chapter offers in these types (published, readable)."""
    if not chapter_ids or not question_types:
        return {}
    family = func.coalesce(BankRow.family_root_id, BankRow.master_id)
    conditions = _chapter_conditions(
        principal,
        chapter_ids=chapter_ids,
        question_types=question_types,
        difficulty_min=None,
        difficulty_max=None,
        language=None,
        leave_out=(),
        only=only,
    )
    rows = session.execute(
        select(BankRow.chapter_id, func.count(func.distinct(family)))
        .where(*conditions)
        .group_by(BankRow.chapter_id)
    ).all()
    return {chapter: int(count) for chapter, count in rows if chapter is not None}


def published_facts(
    session: Session, principal: Principal, master_ids: list[UUID]
) -> dict[UUID, ChapterDrawn]:
    """M15 15c. What a paper needs to know of questions the caller chose: only those that are
    published, not archived and readable by the caller come back."""
    organization_id = principal.tenant_context.organization_id
    if organization_id is None or not master_ids:
        return {}
    family = func.coalesce(BankRow.family_root_id, BankRow.master_id)
    rows = session.execute(
        select(
            BankRow.master_id,
            BankRow.code,
            BankRow.question_type,
            BankRow.chapter_id,
            BankRow.difficulty,
            family.label("family"),
        ).where(
            BankRow.organization_id == organization_id,
            _readable(principal),
            BankRow.state == "PUBLISHED",
            BankRow.is_archived.is_(False),
            BankRow.master_id.in_(master_ids),
        )
    ).all()
    return {
        r.master_id: ChapterDrawn(
            r.master_id, r.code, r.question_type, r.chapter_id, r.family, r.difficulty
        )
        for r in rows
        if r.question_type is not None and r.chapter_id is not None
    }
