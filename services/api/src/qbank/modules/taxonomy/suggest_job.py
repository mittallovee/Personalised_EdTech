"""The job behind "Suggest links": asks the model once per batch of concepts (M10 10d, C-07).

Runs in the normal worker (it holds the AI keys), one batch at a time in three short steps, so
nothing is held while a provider thinks (the same shape as reading the pages of a document):

    1  a transaction: the batch is marked running and its cost reserved against the budget of the
       admin who pressed the button
    2  no transaction: the provider is asked
    3  a transaction: the cost is settled and the proposals are saved as PROPOSED links

A crash between 1 and 3 leaves a batch marked running with a reservation: the next attempt gives
the reservation back and asks again. A cancelled run starts no further batch. The model's answer is
data: ``suggest_prompt.read_answer`` keeps only ids we sent, and each proposal is checked against
the coaching's links before it is saved (nothing is saved that was rejected before, that already
exists, that would make a loop, or that passes a limit); what was refused is counted on the run.
"""

from collections import Counter
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

import structlog
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from qbank.core.db import Database
from qbank.core.errors import AppError
from qbank.core.ids import new_id
from qbank.core.jobs import Job, JobHandler, JobRegistry, PermanentJobError
from qbank.core.secretbox import Keyring
from qbank.modules.ai.public import (
    ProviderFactory,
    make_call,
    release_reservation,
    reserve_call,
    settle_call,
)
from qbank.modules.notifications.public import notify
from qbank.modules.taxonomy.links import leads_to
from qbank.modules.taxonomy.locks import lock_concept_links
from qbank.modules.taxonomy.models import Concept, ConceptEdge
from qbank.modules.taxonomy.suggest import SUGGEST_JOB, discipline_concepts
from qbank.modules.taxonomy.suggest_models import ConceptLinkBatch, ConceptLinkRun
from qbank.modules.taxonomy.suggest_prompt import (
    BadAnswer,
    Named,
    Proposal,
    build_request,
    read_answer,
)

log = structlog.get_logger("qbank.taxonomy")


def _who(job: Job) -> tuple[UUID, UUID]:
    if job.organization_id is None or job.created_by is None:
        raise PermanentJobError("the job has no coaching or person")
    return job.organization_id, job.created_by


def _running(database: Database, job: Job, run_id: UUID) -> bool:
    with database.transaction(job.tenant_context) as session:
        run = session.get(ConceptLinkRun, run_id)
        return run is not None and run.state == "RUNNING"


def _finish(
    database: Database, job: Job, run_id: UUID, *, state: str, error: str | None = None
) -> None:
    with database.transaction(job.tenant_context) as session:
        run = session.get(ConceptLinkRun, run_id)
        if run is None or run.state != "RUNNING":
            return  # already closed (a cancel while the last batch was running)
        run.state, run.error_code, run.finished_at = state, error, datetime.now(UTC)
        notify(
            session,
            organization_id=run.organization_id,
            user_id=run.requested_by,
            kind="CONCEPT_LINKS_SUGGESTED",
            data={
                "run_id": str(run.id),
                "state": state,
                "proposed": run.proposed,
                "batches_failed": run.batches_failed,
            },
        )


def suggest_handler(
    database: Database, keyring: Keyring | None, providers: ProviderFactory
) -> JobHandler:
    def handle(_session: object, job: Job) -> None:
        try:
            run_id = UUID(str(job.payload.get("run_id")))
        except ValueError:
            raise PermanentJobError("the job names no run") from None
        organization_id, _user = _who(job)
        with database.transaction(job.tenant_context) as session:
            run = session.get(ConceptLinkRun, run_id)
            if run is None:
                raise PermanentJobError("no such run in this coaching")
            if run.state != "RUNNING":
                return  # finished or cancelled: nothing to do (idempotent)
            model_ref, subject_id = run.model_ref, run.subject_id
            batches = list(
                session.scalars(
                    select(ConceptLinkBatch)
                    .where(ConceptLinkBatch.run_id == run_id)
                    .order_by(ConceptLinkBatch.batch_no)
                )
            )
            for dead in batches:  # a batch a dead attempt left running: give its money back
                if dead.state == "RUNNING" and dead.ledger_id is not None:
                    release_reservation(
                        session, organization_id=organization_id, run_id=dead.ledger_id
                    )
                    dead.state = "PENDING"
            todo = [b.id for b in batches if b.state in ("PENDING", "RUNNING")]
            _subject, everything, _ids = discipline_concepts(session, subject_id)
        stopped: str | None = None
        for batch_id in todo:
            if not _running(database, job, run_id):
                return  # cancelled: the batch asked last finished, no new one is started
            stopped = _ask_one(
                database, job, keyring, providers, run_id, batch_id, model_ref, everything
            )
            if stopped is not None:
                break
        with database.transaction(job.tenant_context) as session:
            run = session.get(ConceptLinkRun, run_id)
            done = run.batches_done if run is not None else 0
            failed = run.batches_failed if run is not None else 0
        if stopped is not None:
            _finish(database, job, run_id, state="PARTIAL" if done else "FAILED", error=stopped)
        elif done == 0:
            _finish(database, job, run_id, state="FAILED", error="NO_BATCH_ANSWERED")
        else:
            _finish(database, job, run_id, state="PARTIAL" if failed else "DONE")

    return handle


def _ask_one(
    database: Database,
    job: Job,
    keyring: Keyring | None,
    providers: ProviderFactory,
    run_id: UUID,
    batch_id: UUID,
    model_ref: UUID,
    everything: list[Named],
) -> str | None:
    """Ask for one batch. Returns a code when the whole run must stop (budget, key, model)."""
    organization_id, user_id = _who(job)
    ledger_id = new_id()
    with database.transaction(job.tenant_context) as session:
        batch = session.get(ConceptLinkBatch, batch_id)
        if batch is None or batch.state not in ("PENDING", "RUNNING"):
            return None
        wanted = set(batch.concept_ids)
        asked = [n for n in everything if n.id in wanted]  # active ones, in the run's order
        if not asked:  # all retired since the run started: nothing to ask
            batch.state, batch.finished_at = "DONE", datetime.now(UTC)
            _count(session, run_id, proposed=0, dropped=Counter(), cost=Decimal(0), failed=False)
            return None
        request = build_request(model_id="", batch=asked, everything=everything)
        try:
            call = reserve_call(
                session,
                keyring,
                organization_id=organization_id,
                user_id=user_id,
                model_id=model_ref,
                request=request,
                run_id=ledger_id,
            )
        except AppError as problem:
            return problem.code  # budget used up, no key, model not usable: stop the run
        batch.state, batch.ledger_id, batch.started_at = "RUNNING", ledger_id, datetime.now(UTC)
    request = build_request(model_id=call.model.model_id, batch=asked, everything=everything)
    outcome = make_call(call, providers, request)
    with database.transaction(job.tenant_context) as session:
        spent = settle_call(session, call, outcome) or Decimal(0)
        batch = session.get(ConceptLinkBatch, batch_id)
        if batch is None:
            return None
        error: str | None = None
        saved = 0
        dropped: Counter[str] = Counter()
        if outcome.result is None:
            error = f"AI_PROVIDER_{outcome.failure}"
        else:
            try:
                reading = read_answer(
                    outcome.result.data,
                    batch={n.id for n in asked},
                    choices={n.id for n in everything},
                )
            except BadAnswer:
                error = "AI_OUTPUT_INVALID"
            else:
                dropped = reading.dropped
                saved = save_proposals(session, organization_id, run_id, reading.proposals, dropped)
        batch.state = "FAILED" if error else "DONE"
        batch.error_code, batch.proposed, batch.dropped = error, saved, dict(dropped)
        batch.cost_usd, batch.finished_at = spent, datetime.now(UTC)
        _count(session, run_id, proposed=saved, dropped=dropped, cost=spent, failed=bool(error))
    return None


def _count(
    session: Session,
    run_id: UUID,
    *,
    proposed: int,
    dropped: Counter[str],
    cost: Decimal,
    failed: bool,
) -> None:
    run = session.get(ConceptLinkRun, run_id)
    if run is None:
        return
    merged = Counter({k: int(v) for k, v in run.dropped.items()}) + dropped
    run.dropped = dict(merged)
    run.proposed += proposed
    run.cost_usd = (run.cost_usd or Decimal(0)) + cost
    if failed:
        run.batches_failed += 1
    else:
        run.batches_done += 1


def save_proposals(
    session: Session,
    organization_id: UUID,
    run_id: UUID,
    proposals: list[Proposal],
    dropped: Counter[str],
) -> int:
    """Save the proposals that pass the coaching's own rules as PROPOSED links; count the rest.
    Takes the link lock first, like every writer of links, so the checks and the inserts agree."""
    lock_concept_links(session, organization_id)
    ends = {p.prerequisite_id for p in proposals} | {p.dependent_id for p in proposals}
    active = {
        c.id
        for c in session.scalars(
            select(Concept).where(Concept.id.in_(ends), Concept.state == "ACTIVE")
        )
    }
    saved = 0
    for proposal in proposals:
        before, after = proposal.prerequisite_id, proposal.dependent_id
        known = session.scalars(
            select(ConceptEdge).where(
                ConceptEdge.prerequisite_id == before, ConceptEdge.dependent_id == after
            )
        ).first()
        if before not in active or after not in active:
            dropped["NOT_ACTIVE"] += 1
        elif known is not None:  # rejected before (never proposed again), or already there
            dropped["REJECTED_BEFORE" if known.state == "REJECTED" else "EXISTS"] += 1
        elif leads_to(session, after, before):  # contradicts approved links
            dropped["CYCLE"] += 1
        else:
            try:
                with session.begin_nested():
                    session.add(
                        ConceptEdge(
                            id=new_id(),
                            organization_id=organization_id,
                            prerequisite_id=before,
                            dependent_id=after,
                            state="PROPOSED",
                            source="AI",
                            reason=proposal.reason,
                            run_id=run_id,
                        )
                    )
                    session.flush()
                saved += 1
            except IntegrityError as error:
                constraint = getattr(getattr(error.orig, "diag", None), "constraint_name", "")
                dropped["LIMIT" if "most_per" in str(constraint) else "REFUSED"] += 1
    return saved


def register_jobs(
    registry: JobRegistry, database: Database, keyring: Keyring | None, providers: ProviderFactory
) -> None:
    registry.register(SUGGEST_JOB, suggest_handler(database, keyring, providers))
