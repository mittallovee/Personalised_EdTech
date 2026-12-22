"""Readable members of a coaching's question families (L-06)."""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import NotFound
from qbank.core.permissions import Action, require
from qbank.modules.search.models import BankRow
from qbank.modules.search.service import _readable


@dataclass(frozen=True, slots=True)
class FamilyStats:
    size: int
    translations: int
    variants: int
    languages: list[str]


def family_stats(
    session: Session, principal: Principal, rows: list[BankRow]
) -> dict[UUID, FamilyStats]:
    """Group once for the page, independent of the filters that selected its rows."""
    require(principal, Action.CREATE_QUESTIONS)
    roots = {row.family_root_id for row in rows if row.family_root_id is not None}
    totals: dict[UUID, FamilyStats] = {}
    if roots:
        query = (
            select(
                BankRow.family_root_id,
                func.count(),
                func.count().filter(BankRow.origin == "TRANSLATION"),
                func.count().filter(BankRow.origin == "VARIANT"),
                func.array_agg(BankRow.language.distinct()).filter(
                    BankRow.state == "PUBLISHED", BankRow.language.is_not(None)
                ),
            )
            .where(
                BankRow.organization_id == principal.tenant_context.organization_id,
                _readable(principal),
                BankRow.family_root_id.in_(roots),
            )
            .group_by(BankRow.family_root_id)
        )
        for root, size, translations, variants, codes in session.execute(query):
            if root is not None:
                names = sorted(code for code in codes or [] if code is not None)
                totals[root] = FamilyStats(size, translations, variants, names)

    result: dict[UUID, FamilyStats] = {}
    for row in rows:
        family = totals.get(row.family_root_id) if row.family_root_id is not None else None
        if family is None:
            # Unknown roots must never be grouped together, even during the backfill.
            published = row.state == "PUBLISHED"
            languages = [row.language] if published and row.language is not None else []
            result[row.master_id] = FamilyStats(1, 0, 0, languages)
        else:
            result[row.master_id] = FamilyStats(
                family.size,
                family.translations - int(row.origin == "TRANSLATION"),
                family.variants - int(row.origin == "VARIANT"),
                family.languages,
            )
    return result


@dataclass(frozen=True, slots=True)
class FamilyRow:
    id: UUID
    code: str
    origin: str
    language: str | None
    state: str


def family_rows(
    session: Session, principal: Principal, question_id: UUID, *, limit: int
) -> list[FamilyRow]:
    """Return the readable family of a readable bank question, root first."""
    require(principal, Action.CREATE_QUESTIONS)
    visible = (
        BankRow.organization_id == principal.tenant_context.organization_id,
        _readable(principal),
    )
    anchor = session.scalar(select(BankRow).where(*visible, BankRow.master_id == question_id))
    if anchor is None:
        raise NotFound("No such question.")
    root = anchor.family_root_id
    same = BankRow.master_id == question_id if root is None else BankRow.family_root_id == root
    query = (
        select(BankRow)
        .where(*visible, same)
        .order_by((BankRow.master_id == (root or question_id)).desc(), BankRow.code)
        .limit(limit)
    )
    return [
        FamilyRow(row.master_id, row.code, row.origin, row.language, row.state)
        for row in session.scalars(query)
    ]
