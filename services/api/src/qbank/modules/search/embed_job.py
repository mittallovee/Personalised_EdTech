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

from uuid import UUID, uuid5

import structlog

from qbank.core.db import Database
from qbank.core.errors import AppError
from qbank.core.jobs import Job, JobHandler, JobRegistry, PermanentJobError
from qbank.core.secretbox import Keyring
from qbank.modules.ai.public import (
    EmbeddingCall,
    ProviderErrorKind,
    ProviderFactory,
    embedding_target,
    make_embedding,
    release_reservation,
    reserve_embedding,
    settle_embedding,
)
from qbank.modules.search.embeddings import (
    EMBED_JOB,
    embedding_text,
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
        call: EmbeddingCall | None = None
        with database.transaction(job.tenant_context) as session:
            for earlier in range(1, job.attempts):  # an attempt that died: give its money back
                release_reservation(
                    session, organization_id=organization_id, run_id=_ledger_id(job, earlier)
                )
            target = embedding_target(session)
            if target is None:
                return  # switched off since it was queued
            row = session.get(BankRow, (organization_id, master_id))
            now = _current(row, target.model_ref)
            if now is None or now[2] != wanted:
                return  # changed since: the newer save queued its own job
            if stored_hash(session, master_id) == wanted:
                return  # already done (a retried job)
            sent, cut, _hash = now
            try:
                call = reserve_embedding(
                    session,
                    keyring,
                    organization_id=organization_id,
                    texts=[sent],
                    run_id=_ledger_id(job, job.attempts),
                )
            except AppError as refused:  # off, cap or budget reached, no key, model unusable
                log.info("embedding_not_made", master_id=str(master_id), reason=refused.code)
                return
        outcome = make_embedding(call, providers, [sent])
        with database.transaction(job.tenant_context) as session:
            settle_embedding(session, call, outcome)
            if outcome.result is not None:
                row = session.get(BankRow, (organization_id, master_id))
                still = _current(row, call.model.id)
                if still is not None and still[2] == wanted:
                    save_embedding(
                        session,
                        organization_id=organization_id,
                        master_id=master_id,
                        hash_=wanted,
                        model_ref=call.model.id,
                        model_id=call.model.model_id,
                        vector=outcome.result.vectors[0],
                        truncated=cut,
                    )
        if outcome.failure is not None:
            log.warning(
                "embedding_failed",
                master_id=str(master_id),
                kind=outcome.failure,
                attempt=job.attempts,
            )
            if outcome.failure in _PASSING:
                raise EmbeddingFailed(outcome.failure)
            raise PermanentJobError(f"the provider refused: {outcome.failure}")
        log.info("embedding_made", master_id=str(master_id), latency_ms=outcome.latency_ms)

    return handle


def register_jobs(
    registry: JobRegistry, database: Database, keyring: Keyring | None, providers: ProviderFactory
) -> None:
    registry.register(EMBED_JOB, embed_handler(database, keyring, providers))
