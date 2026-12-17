"""The job that embeds one question for Find similar (M11 11c, F-04; design note §6, M11-D5).

Runs in the normal worker (it holds the AI keys) in three short steps, so nothing is held while
the provider works, the same shape as "Suggest links":

    1  a transaction: the question's text re-read from the bank (the queued hash is only a
       label), and the cost reserved against the monthly cap and the charged admin's budget
    2  no transaction: the provider is asked for 768 numbers, which are checked
    3  a transaction: the cost settled, and the vector saved if the text is still the same

The save never waits for any of this: a provider outage leaves the question saved and simply not
yet searchable by meaning. The cap or a budget stops embedding quietly (the backfill catches up
later); a provider that is busy or down is retried with growing waits; anything else is final.
Logs carry ids and kinds of failure, never the text, the vector or the key.

Each attempt reserves under its own id, made from the job and the attempt number, so an attempt
that died between steps 1 and 3 is found and its reservation given back by the next one.
"""

from dataclasses import dataclass
from uuid import UUID, uuid5

import structlog
from sqlalchemy.orm import Session

from qbank.core.db import Database
from qbank.core.errors import AppError
from qbank.core.jobs import Job, JobHandler, JobRegistry, PermanentJobError
from qbank.core.secretbox import Keyring
from qbank.modules.ai.public import (
    EmbeddingCall,
    ProviderErrorKind,
    ProviderFactory,
    backfill_current,
    embedding_target,
    end_backfill,
    make_embedding,
    release_reservation,
    reserve_embedding,
    settle_embedding,
)
from qbank.modules.search.embeddings import (
    BACKFILL_BATCH,
    BACKFILL_JOB,
    EMBED_JOB,
    due_batch,
    embedding_text,
    queue_backfill,
    save_embedding,
    stored_hash,
    text_hash,
)
from qbank.modules.search.models import BankRow

log = structlog.get_logger("qbank.search")

# Worth another attempt later; any other failure would fail the same way again.
_PASSING = {
    ProviderErrorKind.RATE_LIMITED.value,
    ProviderErrorKind.TIMEOUT.value,
    ProviderErrorKind.UNAVAILABLE.value,
}


class EmbeddingFailed(Exception):
    """A passing provider failure: the job is tried again later."""


def _ledger_id(job: Job, attempt: int) -> UUID:
    return uuid5(job.id, f"embed-attempt-{attempt}")


def _current(row: BankRow | None, model_ref: UUID) -> tuple[str, bool, str] | None:
    """The text the bank shows now, whether it was cut, and its hash; ``None`` when there is
    nothing to embed (gone, archived, empty)."""
    if row is None or row.is_archived:
        return None
    sent, cut = embedding_text(row.match_text)
    if not sent:
        return None
    return sent, cut, text_hash(model_ref, sent)


@dataclass(frozen=True, slots=True)
class _Item:
    master_id: UUID
    text: str
    cut: bool
    hash: str


def _embed(
    database: Database,
    job: Job,
    keyring: Keyring | None,
    providers: ProviderFactory,
    items: list[_Item],
) -> str | None:
    """Reserve, ask and save for these questions in one provider call. Returns ``None`` when it
    is done, or the code of a refusal or a final failure. A passing failure raises (retried)."""
    organization_id = job.organization_id
    if organization_id is None:  # the handlers check this first
        raise PermanentJobError("the job has no coaching")
    call: EmbeddingCall
    with database.transaction(job.tenant_context) as session:
        try:
            call = reserve_embedding(
                session,
                keyring,
                organization_id=organization_id,
                texts=[item.text for item in items],
                run_id=_ledger_id(job, job.attempts),
            )
        except AppError as refused:  # off, cap or budget reached, no key, model unusable
            log.info("embedding_not_made", questions=len(items), reason=refused.code)
            return refused.code
    outcome = make_embedding(call, providers, [item.text for item in items])
    saved = 0
    with database.transaction(job.tenant_context) as session:
        settle_embedding(session, call, outcome)
        if outcome.result is not None:
            for item, vector in zip(items, outcome.result.vectors, strict=True):
                row = session.get(BankRow, (organization_id, item.master_id))
                still = _current(row, call.model.id)
                if still is None or still[2] != item.hash:
                    continue  # changed meanwhile: its own job will embed the new text
                save_embedding(
                    session,
                    organization_id=organization_id,
                    master_id=item.master_id,
                    hash_=item.hash,
                    model_ref=call.model.id,
                    model_id=call.model.model_id,
                    vector=vector,
                    truncated=item.cut,
                )
                saved += 1
    if outcome.failure is not None:
        log.warning(
            "embedding_failed", questions=len(items), kind=outcome.failure, attempt=job.attempts
        )
        if outcome.failure in _PASSING:
            raise EmbeddingFailed(outcome.failure)
        return f"AI_PROVIDER_{outcome.failure}"
    log.info("embedding_made", questions=len(items), saved=saved, latency_ms=outcome.latency_ms)
    return None


def _release_earlier(session: Session, job: Job, organization_id: UUID) -> None:
    for earlier in range(1, job.attempts):  # an attempt that died: give its money back
        release_reservation(
            session, organization_id=organization_id, run_id=_ledger_id(job, earlier)
        )


def embed_handler(
    database: Database, keyring: Keyring | None, providers: ProviderFactory
) -> JobHandler:
    def handle(_session: object, job: Job) -> None:
        organization_id = job.organization_id
        if organization_id is None:
            raise PermanentJobError("the job has no coaching")
        try:
            master_id = UUID(str(job.payload.get("master_id")))
        except ValueError:
            raise PermanentJobError("the job names no question") from None
        wanted = str(job.payload.get("hash", ""))
        with database.transaction(job.tenant_context) as session:
            _release_earlier(session, job, organization_id)
            target = embedding_target(session)
            if target is None:
                return  # switched off since it was queued
            now = _current(session.get(BankRow, (organization_id, master_id)), target.model_ref)
            if now is None or now[2] != wanted:
                return  # changed since: the newer save queued its own job
            if stored_hash(session, master_id) == wanted:
                return  # already done (a retried job)
        stopped = _embed(
            database, job, keyring, providers, [_Item(master_id, now[0], now[1], wanted)]
        )
        if stopped is not None and stopped.startswith("AI_PROVIDER_"):
            raise PermanentJobError(f"the provider refused: {stopped}")

    return handle


def backfill_handler(
    database: Database, keyring: Keyring | None, providers: ProviderFactory
) -> JobHandler:
    """One batch of a preparation run (``search.embed_backfill``), then the next batch queued."""

    def handle(_session: object, job: Job) -> None:
        organization_id = job.organization_id
        if organization_id is None or job.created_by is None:
            raise PermanentJobError("the job has no coaching or person")
        try:
            run_id = UUID(str(job.payload.get("run")))
            raw_after = job.payload.get("after")
            after = UUID(str(raw_after)) if raw_after else None
        except ValueError:
            raise PermanentJobError("the job names no run") from None
        with database.transaction(job.tenant_context) as session:
            _release_earlier(session, job, organization_id)
            if not backfill_current(session, run_id):
                return  # cancelled, finished or replaced
            target = embedding_target(session)
            if target is None:
                return
            batch = due_batch(session, target.model_ref, after=after)
            items = []
            for master_id, match_text in batch:
                sent, cut = embedding_text(match_text)
                items.append(_Item(master_id, sent, cut, text_hash(target.model_ref, sent)))
            if not items:
                end_backfill(session, run_id, None)
                log.info("embedding_backfill_done", run=str(run_id))
                return
        stopped = _embed(database, job, keyring, providers, items)
        with database.transaction(job.tenant_context) as session:
            if stopped is not None:
                end_backfill(session, run_id, stopped)
                log.info("embedding_backfill_stopped", run=str(run_id), reason=stopped)
            elif len(batch) < BACKFILL_BATCH:
                end_backfill(session, run_id, None)
                log.info("embedding_backfill_done", run=str(run_id))
            elif backfill_current(session, run_id):
                queue_backfill(
                    session,
                    organization_id=organization_id,
                    run_id=run_id,
                    user_id=job.created_by,
                    after=batch[-1][0],
                )

    return handle


def register_jobs(
    registry: JobRegistry, database: Database, keyring: Keyring | None, providers: ProviderFactory
) -> None:
    registry.register(EMBED_JOB, embed_handler(database, keyring, providers))
    registry.register(BACKFILL_JOB, backfill_handler(database, keyring, providers))
