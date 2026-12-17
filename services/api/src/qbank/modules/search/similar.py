"""Find similar: the questions whose meaning is closest to one question (M11 11d, F-04; design
note §7, M11-D7, M11-D8; ADR-0031).

Exact search (no index, M11-D3): the question's vector is compared with every vector of the same
coaching made by the same model and size, by cosine distance, closest first. Only questions the
person may read are offered (the bank's visibility rule), never an archived one and never the
question itself. The query runs in the coaching's database context, so row-level security keeps
it to the coaching even if a condition here were missing.

It is evidence only: nothing here approves, merges or changes anything.
"""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal
from uuid import UUID

from psycopg.errors import QueryCanceled
from sqlalchemy import Float, and_, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import Conflict, NotFound
from qbank.core.permissions import Action, is_allowed, require
from qbank.modules.search.embeddings import QuestionEmbedding
from qbank.modules.search.models import BankRow
from qbank.modules.search.service import BankFilters, SearchTimedOut, _conditions, _readable

MOST = 20
DEFAULT = 10

Closeness = Literal["VERY_CLOSE", "CLOSE", "RELATED"]
# Cosine distance (0 = the same direction, 1 = unrelated, 2 = opposite) below which a neighbour is
# called "very close" or "close". First values from made-up examples, NOT measured with a real
# model: the first real bank is the real measurement (M11-D7). Ranking uses the distance itself.
VERY_CLOSE_BELOW = Decimal("0.10")
CLOSE_BELOW = Decimal("0.25")


def closeness(distance: Decimal) -> Closeness:
    if distance < VERY_CLOSE_BELOW:
        return "VERY_CLOSE"
    if distance < CLOSE_BELOW:
        return "CLOSE"
    return "RELATED"


@dataclass(frozen=True, slots=True)
class Neighbour:
    row: BankRow
    distance: Decimal
    closeness: Closeness
    exact_duplicate: bool  # also an exact duplicate of the question (the duplicate check says so)


@dataclass(frozen=True, slots=True)
class Similar:
    neighbours: list[Neighbour]
    other_model: bool  # the question's vector is from a model no longer chosen (being redone)
    show_distance: bool  # admins see the number; everyone sees the word


def find_similar(
    session: Session,
    principal: Principal,
    *,
    master_id: UUID,
    limit: int,
    timeout_ms: int,
) -> Similar:
    # Imported here for the reason given in ``embeddings.queue_embedding``.
    from qbank.modules.ai.public import embedding_target

    require(principal, Action.CREATE_QUESTIONS)
    organization_id = principal.tenant_context.organization_id
    source = session.scalars(
        select(BankRow).where(
            BankRow.organization_id == organization_id,
            BankRow.master_id == master_id,
            _readable(principal),
        )
    ).first()
    if source is None:  # also another coaching's question, or a draft that is not yours
        raise NotFound("No such question.")
    target = embedding_target(session)
    if target is None:
        raise Conflict(
            "Find similar is switched off. An admin can switch it on under AI settings.",
            code="FIND_SIMILAR_OFF",
        )
    own = session.scalars(
        select(QuestionEmbedding).where(QuestionEmbedding.master_id == master_id)
    ).first()
    if own is None or source.is_archived:
        raise Conflict(
            "This question is not searchable by meaning yet. Try again in a minute.",
            code="EMBEDDING_NOT_READY",
        )
    mine = (
        select(QuestionEmbedding.embedding)
        .where(QuestionEmbedding.master_id == master_id)
        .scalar_subquery()
    )
    distance = QuestionEmbedding.embedding.op("<=>", return_type=Float)(mine).label("distance")
    query = (
        select(BankRow, distance)
        .join(
            QuestionEmbedding,
            and_(
                QuestionEmbedding.organization_id == BankRow.organization_id,
                QuestionEmbedding.master_id == BankRow.master_id,
            ),
        )
        .where(
            *_conditions(principal, BankFilters()),  # readable, not archived, this coaching
            BankRow.master_id != master_id,
            # Never compare vectors of another model or size (ADR-0031).
            QuestionEmbedding.model_ref == own.model_ref,
            QuestionEmbedding.dimensions == own.dimensions,
        )
        .order_by(distance, BankRow.master_id)
        .limit(limit)
    )
    session.execute(
        text("SELECT set_config('statement_timeout', :timeout, true)"),
        {"timeout": str(timeout_ms)},
    )
    try:
        rows = list(session.execute(query))
    except OperationalError as error:
        if isinstance(error.orig, QueryCanceled):
            raise SearchTimedOut(
                "Finding similar questions took too long. Please try again in a moment."
            ) from error
        raise
    neighbours = []
    for row, raw in rows:
        value = Decimal(str(raw)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        neighbours.append(
            Neighbour(
                row=row,
                distance=value,
                closeness=closeness(value),
                exact_duplicate=source.duplicate_key is not None
                and row.duplicate_key == source.duplicate_key,
            )
        )
    return Similar(
        neighbours=neighbours,
        other_model=own.model_ref != target.model_ref,
        show_distance=is_allowed(principal, Action.MANAGE_AI_SETTINGS),
    )
