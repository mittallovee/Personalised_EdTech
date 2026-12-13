"""Routes for "Suggest links": start a run (or ask what it would cost), watch it, cancel it
(M10 10d, C-07). Owner and admins; the run is charged to the admin who starts it."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response, status
from pydantic import BaseModel, Field

from qbank.core.auth import CurrentPrincipal
from qbank.core.db import Database, get_database
from qbank.core.idempotency import IdempotencyKeyHeader
from qbank.modules.taxonomy import suggest as service
from qbank.modules.taxonomy.suggest_models import ConceptLinkRun

router = APIRouter(prefix="/api/v1/taxonomy/concept-link-runs", tags=["taxonomy"])

_DENIED: dict[int | str, dict[str, Any]] = {
    403: {"description": "Your role may not do this (`PERMISSION_DENIED`)"}
}
_NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"description": "No such run, subject or model in your coaching (`NOT_FOUND`)"}
}


class StartLinkRun(BaseModel):
    subject_id: UUID = Field(
        description="A subject; the run covers every subject of the same name (all Physics)."
    )
    model_id: UUID = Field(description="One of the coaching's AI models (Admin, AI, Models).")
    dry_run: bool = Field(
        default=False, description="True answers with the estimate and starts nothing."
    )


class LinkRunEstimate(BaseModel):
    discipline: str = Field(description="The subject's name, for example Physics.")
    concepts: int
    batches: int
    estimate_usd: Decimal | None = Field(
        description="The most this could cost, from the model's prices and the longest answers"
        " allowed. It is an estimate: the real cost is usually lower. Null when the model has no"
        " known price."
    )


class LinkRunOut(BaseModel):
    id: UUID
    discipline: str
    subject_id: UUID
    requested_by: UUID
    model_id: UUID
    state: str = Field(description="RUNNING, DONE, PARTIAL, FAILED or CANCELLED.")
    concepts_total: int
    batches_total: int
    batches_done: int
    batches_failed: int
    estimate_usd: Decimal | None
    cost_usd: Decimal
    proposed: int = Field(description="Links saved for review.")
    dropped: dict[str, int] = Field(
        description="Proposals not saved, by reason (UNKNOWN_ID, SELF, DUPLICATE, TOO_MANY,"
        " NOT_IN_BATCH, BAD_ENTRY, NOT_ACTIVE, EXISTS, REJECTED_BEFORE, CYCLE, LIMIT, REFUSED)."
    )
    error_code: str | None
    started_at: datetime
    finished_at: datetime | None


class LinkRunList(BaseModel):
    data: list[LinkRunOut]


def describe(run: ConceptLinkRun) -> LinkRunOut:
    return LinkRunOut(
        id=run.id,
        discipline=run.discipline,
        subject_id=run.subject_id,
        requested_by=run.requested_by,
        model_id=run.model_ref,
        state=run.state,
        concepts_total=run.concepts_total,
        batches_total=run.batches_total,
        batches_done=run.batches_done,
        batches_failed=run.batches_failed,
        estimate_usd=run.estimate_usd,
        cost_usd=run.cost_usd,
        proposed=run.proposed,
        dropped={k: int(v) for k, v in run.dropped.items()},
        error_code=run.error_code,
        started_at=run.started_at,
        finished_at=run.finished_at,
    )


@router.post(
    "",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Suggest prerequisite links for a subject with AI (or ask what it would cost)",
    description=(
        "Owner and admins, who may use AI. With `dry_run: true` the answer (200) is the number of"
        " concepts and batches and the most it could cost, and nothing starts. Otherwise the run"
        " starts in the background (202), is charged to your AI budget, and its proposals wait for"
        " review: nothing proposed is used until an admin approves it. Send an `Idempotency-Key`"
        " so a retry does not start a second run."
    ),
    responses={
        **_DENIED,
        **_NOT_FOUND,
        409: {
            "description": "A run is already going for this subject"
            " (`CONCEPT_LINK_RUN_ACTIVE`), the model or key cannot be used"
            " (`AI_MODEL_DISABLED`, `AI_KEY_MISSING`...), or the Idempotency-Key was used for a"
            " different request (`IDEMPOTENCY_KEY_REUSED`)"
        },
        422: {
            "description": "The subject has no active concepts (`CONCEPT_RUN_EMPTY`) or too many"
            " (`CONCEPT_RUN_TOO_LARGE`)"
        },
    },
)
def start_run(
    body: StartLinkRun,
    principal: CurrentPrincipal,
    request: Request,
    response: Response,
    database: Annotated[Database, Depends(get_database)],
    idempotency_key: Annotated[str | None, IdempotencyKeyHeader] = None,
) -> LinkRunEstimate | LinkRunOut:
    with database.transaction(principal.tenant_context) as session:
        if body.dry_run:
            response.status_code = status.HTTP_200_OK
            found = service.estimate_run(session, principal, body.subject_id, body.model_id)
            return LinkRunEstimate(
                discipline=found.discipline,
                concepts=found.concepts,
                batches=found.batches,
                estimate_usd=found.estimate_usd,
            )
        run = service.start_run(
            session,
            principal,
            body.subject_id,
            body.model_id,
            idempotency_key=idempotency_key,
            request_id=request.state.request_id,
        )
        response.headers["Location"] = f"/api/v1/taxonomy/concept-link-runs/{run.id}"
        return describe(run)


@router.get(
    "",
    summary="The latest runs of Suggest links",
    responses={**_DENIED},
)
def list_runs(
    principal: CurrentPrincipal, database: Annotated[Database, Depends(get_database)]
) -> LinkRunList:
    with database.transaction(principal.tenant_context) as session:
        return LinkRunList(data=[describe(r) for r in service.recent_runs(session, principal)])


@router.get(
    "/{run_id}",
    summary="One run of Suggest links",
    responses={**_DENIED, **_NOT_FOUND},
)
def get_run(
    run_id: UUID,
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
) -> LinkRunOut:
    with database.transaction(principal.tenant_context) as session:
        return describe(service.get_run(session, principal, run_id))


@router.post(
    "/{run_id}/cancel",
    summary="Stop a running run",
    description="The batch being asked finishes; the others are not started. What was proposed"
    " stays for review.",
    responses={
        **_DENIED,
        **_NOT_FOUND,
        409: {"description": "The run has already finished (`CONCEPT_LINK_RUN_FINISHED`)"},
    },
)
def cancel_run(
    run_id: UUID,
    principal: CurrentPrincipal,
    request: Request,
    database: Annotated[Database, Depends(get_database)],
) -> LinkRunOut:
    with database.transaction(principal.tenant_context) as session:
        run = service.cancel_run(session, principal, run_id, request_id=request.state.request_id)
        return describe(run)
