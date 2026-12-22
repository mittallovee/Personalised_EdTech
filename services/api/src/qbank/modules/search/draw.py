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
            select(ranked.c.master_id, ranked.c.code)
            .where(ranked.c.rank == 1)
            .order_by(across, ranked.c.master_id)
            .limit(wanted * 3 + 10)
        ).all()
        result.picks[question_type] = [Drawn(r.master_id, r.code, question_type) for r in rows]
    return result
