"""Preparing the whole bank for Find similar, stopping it, and deleting every vector (M11 11e,
F-04; design note §6, §9).

New and changed questions are embedded one by one as they are saved (11c). Questions saved before
the switch was on, or before a new model was chosen, wait for a *preparation run*: an admin sees
the cost first (``dry_run``), then starts it; the worker sends batches of up to 100 questions,
each batch reserved, paid and saved like any embedding, and queues the next until none is left.
A cancel is one update (the run in progress stops after its current batch). A cap, a budget or a
refused key stops the run quietly, and the screen says why.

The settings row is the only record of a run: which one is going and why the last one stopped.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import Conflict
from qbank.core.ids import new_id
from qbank.core.permissions import Action, require
from qbank.modules.ai.embedding import ENTITY_TYPE, _org
from qbank.modules.ai.embedding_calls import CHARS_PER_TOKEN, embedding_cost
from qbank.modules.ai.models import AiModel, EmbeddingSetting
from qbank.modules.audit.public import record_event
from qbank.modules.search.public import (
    delete_all_embeddings,
    embedding_progress,
    queue_backfill,
)

CANCELLED = "CANCELLED"


@dataclass(frozen=True, slots=True)
class BackfillEstimate:
    total: int  # questions that can be prepared
    ready: int  # already prepared with the chosen model
    due: int  # still to prepare
    estimate_usd: Decimal | None  # what preparing them would cost at most; None = price unknown
    started: bool  # a run was started (or one was already going)


def _locked(session: Session, organization_id: UUID) -> EmbeddingSetting | None:
    return session.scalars(
        select(EmbeddingSetting)
        .where(EmbeddingSetting.organization_id == organization_id)
        .with_for_update()
    ).first()


def start_backfill(
    session: Session, principal: Principal, *, dry_run: bool, request_id: str | None
) -> BackfillEstimate:
    """Show what preparing the rest of the bank would cost, or start it. Starting while a run is
    going does nothing new (it is the same run)."""
    require(principal, Action.MANAGE_AI_SETTINGS)
    organization_id = _org(principal)
    row = _locked(session, organization_id)
    if row is None or not row.enabled or row.model_id is None or row.charged_user_id is None:
        raise Conflict("Switch Find similar on before preparing the bank.", code="FIND_SIMILAR_OFF")
    model = session.get(AiModel, row.model_id)
    if model is None:  # the foreign key makes this impossible; kept for the type checker
        raise Conflict("Switch Find similar on before preparing the bank.", code="FIND_SIMILAR_OFF")
    progress = embedding_progress(session, model.id)
    due = progress.total - progress.ready
    tokens = -(-progress.due_chars // CHARS_PER_TOKEN)  # rounded up
    estimate = embedding_cost(model, tokens)
    if dry_run or due == 0:
        return BackfillEstimate(progress.total, progress.ready, due, estimate, False)
    if row.backfill_run is None:
        row.backfill_run = new_id()
        row.backfill_started_at, row.backfill_finished_at = datetime.now(UTC), None
        row.backfill_problem = None
        queue_backfill(
            session,
            organization_id=organization_id,
            run_id=row.backfill_run,
            user_id=row.charged_user_id,
        )
        record_event(
            session,
            action="EMBEDDING_BACKFILL_STARTED",
            entity_type=ENTITY_TYPE,
            entity_id=organization_id,
            organization_id=organization_id,
            actor_user_id=principal.user_id,
            actor_is_platform=principal.acting_organization_id is not None,
            request_id=request_id,
            before=None,
            after={
                "questions": due,
                "estimate_usd": format(estimate, "f") if estimate is not None else None,
            },
        )
    return BackfillEstimate(progress.total, progress.ready, due, estimate, True)


def cancel_backfill(session: Session, principal: Principal) -> None:
    """Stop the run going now after its current batch. Harmless when none is going."""
    require(principal, Action.MANAGE_AI_SETTINGS)
    row = _locked(session, _org(principal))
    if row is not None and row.backfill_run is not None:
        row.backfill_run, row.backfill_problem = None, CANCELLED
        row.backfill_finished_at = datetime.now(UTC)


def delete_embeddings(session: Session, principal: Principal, *, request_id: str | None) -> int:
    """Remove every vector of the coaching. Only while Find similar is off, so nothing makes them
    again behind the admin's back. Returns how many were removed."""
    require(principal, Action.MANAGE_AI_SETTINGS)
    organization_id = _org(principal)
    row = _locked(session, organization_id)
    if row is not None and row.enabled:
        raise Conflict(
            "Switch Find similar off before deleting what it prepared.",
            code="EMBEDDING_STILL_ON",
        )
    if row is not None:
        row.backfill_run = None
    removed = delete_all_embeddings(session)
    record_event(
        session,
        action="EMBEDDINGS_DELETED",
        entity_type=ENTITY_TYPE,
        entity_id=organization_id,
        organization_id=organization_id,
        actor_user_id=principal.user_id,
        actor_is_platform=principal.acting_organization_id is not None,
        request_id=request_id,
        before={"vectors": removed},
        after={"vectors": 0},
    )
    return removed


# --- For the worker (the search module's preparation job) ----------------------------------------


def backfill_current(session: Session, run_id: UUID) -> bool:
    """Whether this run is still the one going (not cancelled, finished or replaced)."""
    row = session.scalars(select(EmbeddingSetting)).first()
    return row is not None and row.enabled and row.backfill_run == run_id


def end_backfill(session: Session, run_id: UUID, problem: str | None) -> None:
    """Close the run: done (``problem`` None) or stopped early, with the reason's code."""
    row = session.scalars(select(EmbeddingSetting).with_for_update()).first()
    if row is None or row.backfill_run != run_id:
        return  # cancelled or replaced meanwhile
    row.backfill_run, row.backfill_problem = None, problem
    row.backfill_finished_at = datetime.now(UTC)
