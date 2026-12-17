"""The job behind "Make variants": one model call per variant (M11 11f, H-11, M11-D9).

Runs in the normal worker (it holds the AI keys), one variant at a time in three short steps, the
same shape as "Suggest links":

    1  a transaction: the variant marked running and its cost reserved against the budget of the
       person who asked
    2  no transaction: the provider is asked
    3  a transaction: the cost settled, and the answer checked: a proposal, or dropped with a reason

One bad answer loses one variant, never the request. A cancel stops the variants not yet asked
for. A budget, key or model refusal stops the rest. A crash between 1 and 3 leaves a variant
running with a reservation: the next attempt gives it back and asks again. The question is read
again for every variant, so a variant is made from the text as it is, with the source's labels.
"""

from collections import Counter
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

import structlog
from sqlalchemy import select
from sqlalchemy.orm import Session

from qbank.core.db import Database
from qbank.core.errors import AppError
from qbank.core.ids import new_id
from qbank.core.jobs import Job, JobHandler, JobRegistry, PermanentJobError
from qbank.core.secretbox import Keyring
from qbank.modules.ai.metered import make_call, release_reservation, reserve_call, settle_call
from qbank.modules.ai.orchestrator import ProviderFactory
from qbank.modules.ai.variant_models import VariantItem, VariantRequest
from qbank.modules.ai.variants import VARIANTS_JOB
from qbank.modules.ai.variants_prompt import Dropped, build_request, read_answer
from qbank.modules.identity.public import principal_for
from qbank.modules.notifications.public import notify
from qbank.modules.questions.public import duplicate_key
from qbank.modules.questions.public import read_for_ai as read_question

log = structlog.get_logger("qbank.ai")


def _going(database: Database, job: Job, request_id: UUID) -> bool:
    with database.transaction(job.tenant_context) as session:
        row = session.get(VariantRequest, request_id)
        return row is not None and row.state in ("QUEUED", "RUNNING")


def _seen(session: Session, request: VariantRequest, source_content: dict[str, object]) -> set[str]:
    """Duplicate keys a new variant may not repeat: the source's and earlier proposals'."""
    keys = {duplicate_key(source_content)}
    for item in session.scalars(
        select(VariantItem).where(
            VariantItem.request_id == request.id, VariantItem.state.in_(("PROPOSED", "APPLIED"))
        )
    ):
        keys.add(duplicate_key(item.content))
    return {key for key in keys if key is not None}


def _finish(session: Session, request: VariantRequest, error: str | None) -> None:
    if request.state not in ("QUEUED", "RUNNING"):
        return  # cancelled meanwhile
    states = Counter(
        session.scalars(select(VariantItem.state).where(VariantItem.request_id == request.id))
    )
    if request.proposed == 0:
        request.state = "FAILED"
    elif states["PROPOSED"] + states["APPLIED"] < sum(states.values()):
        request.state = "PARTIAL"
    else:
        request.state = "DONE"
    request.error_code = error if request.state != "DONE" else None
    request.finished_at = datetime.now(UTC)
    notify(
        session,
        organization_id=request.organization_id,
        user_id=request.requested_by,
        kind="VARIANTS_PROPOSED",
        data={
            "request_id": str(request.id),
            "question_id": str(request.source_master_id),
            "state": request.state,
            "proposed": request.proposed,
        },
    )


def variants_handler(
    database: Database, keyring: Keyring | None, providers: ProviderFactory
) -> JobHandler:
    def handle(_session: object, job: Job) -> None:
        if job.organization_id is None or job.created_by is None:
            raise PermanentJobError("the job has no coaching or person")
        try:
            request_id = UUID(str(job.payload.get("request")))
        except ValueError:
            raise PermanentJobError("the job names no request") from None
        with database.transaction(job.tenant_context) as session:
            request = session.get(VariantRequest, request_id)
            if request is None:
                raise PermanentJobError("no such request in this coaching")
            if request.state not in ("QUEUED", "RUNNING"):
                return  # ended or cancelled: nothing to do (idempotent)
            request.state = "RUNNING"
            todo: list[int] = []
            for item in session.scalars(
                select(VariantItem)
                .where(VariantItem.request_id == request_id)
                .order_by(VariantItem.item_no)
            ):
                if item.state == "RUNNING" and item.ledger_id is not None:  # a dead attempt
                    release_reservation(
                        session, organization_id=job.organization_id, run_id=item.ledger_id
                    )
                    item.state = "PENDING"
                if item.state == "PENDING":
                    todo.append(item.item_no)
        stopped: str | None = None
        for number in todo:
            if not _going(database, job, request_id):
                return  # cancelled: the variant asked last finished, no new one is started
            stopped = _ask_one(database, job, keyring, providers, request_id, number)
            if stopped is not None:
                break
        with database.transaction(job.tenant_context) as session:
            request = session.get(VariantRequest, request_id)
            if request is None:
                return
            if stopped is not None:
                for item in session.scalars(
                    select(VariantItem).where(
                        VariantItem.request_id == request_id, VariantItem.state == "PENDING"
                    )
                ):
                    item.state, item.reason = "FAILED", stopped[:60]
            _finish(session, request, stopped)

    return handle


def _ask_one(
    database: Database,
    job: Job,
    keyring: Keyring | None,
    providers: ProviderFactory,
    request_id: UUID,
    number: int,
) -> str | None:
    """Ask for one variant. Returns a code when the whole request must stop (budget, key, model,
    or the source can no longer be read by the person)."""
    organization_id, user_id = job.organization_id, job.created_by
    if organization_id is None or user_id is None:  # checked by the handler
        raise PermanentJobError("the job has no coaching or person")
    ledger_id = new_id()
    with database.transaction(job.tenant_context) as session:
        request = session.get(VariantRequest, request_id)
        item = session.get(VariantItem, (organization_id, request_id, number))
        if request is None or item is None or item.state != "PENDING":
            return None
        person = principal_for(session, user_id)  # B-10: who they are now
        if person is None:
            return "REQUESTER_GONE"
        try:  # read as the person, so a question they may no longer open is not used
            source = read_question(session, person, request.source_master_id)
        except AppError:
            return "SOURCE_UNREADABLE"
        prompt = build_request(
            model_id="",
            source=source.content,
            question_type=item.question_type,
            difficulty=item.difficulty,
            instruction=request.instruction,
        )
        try:
            call = reserve_call(
                session,
                keyring,
                organization_id=organization_id,
                user_id=user_id,
                model_id=request.model_ref,
                request=prompt,
                run_id=ledger_id,
            )
        except AppError as problem:
            return problem.code  # budget used up, no key, model not usable: stop the request
        item.state, item.ledger_id = "RUNNING", ledger_id
        content = source.content
        instruction = request.instruction
        kind, difficulty = item.question_type, item.difficulty
    prompt = build_request(
        model_id=call.model.model_id,
        source=content,
        question_type=kind,
        difficulty=difficulty,
        instruction=instruction,
    )
    outcome = make_call(call, providers, prompt)
    with database.transaction(job.tenant_context) as session:
        spent = settle_call(session, call, outcome) or Decimal(0)
        request = session.get(VariantRequest, request_id)
        item = session.get(VariantItem, (organization_id, request_id, number))
        if request is None or item is None:
            return None
        item.cost_usd, item.finished_at = spent, datetime.now(UTC)
        request.cost_usd = (request.cost_usd or Decimal(0)) + spent
        if outcome.result is None:
            item.state, item.reason = "FAILED", f"AI_PROVIDER_{outcome.failure}"[:60]
            return None
        try:
            made = read_answer(
                outcome.result.data,
                source=content,
                question_type=kind,
                difficulty=difficulty,
                seen=_seen(session, request, content),
            )
        except Dropped as dropped:
            item.state, item.reason = "DROPPED", dropped.reason
            counts = dict(request.dropped or {})
            counts[dropped.reason] = counts.get(dropped.reason, 0) + 1
            request.dropped = counts
            log.info("variant_dropped", request=str(request_id), reason=dropped.reason)
            return None
        item.state, item.content = "PROPOSED", made
        request.proposed += 1
    return None


def register_jobs(
    registry: JobRegistry, database: Database, keyring: Keyring | None, providers: ProviderFactory
) -> None:
    registry.register(VARIANTS_JOB, variants_handler(database, keyring, providers))
