"""Routes of "Make variants" (M11 11f, H-11; design note §9)."""

from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, ConfigDict, Field

from qbank.core.auth import CurrentPrincipal
from qbank.core.db import Database, get_database
from qbank.modules.ai import variants
from qbank.modules.ai.variant_models import VariantItem, VariantRequest

router = APIRouter(prefix="/api/v1", tags=["ai"])

_DENIED: dict[int | str, dict[str, Any]] = {
    403: {"description": "You may not use the AI or create questions (`PERMISSION_DENIED`)"}
}
_NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"description": "No such question or request"}}


class VariantGroup(BaseModel):
    model_config = ConfigDict(extra="forbid")

    count: int = Field(ge=1, le=10)
    question_type: str | None = Field(
        default=None, max_length=30, description="The format; omitted means the source's."
    )
    difficulty: int | None = Field(
        default=None, ge=1, le=10, description="Omitted means the source's."
    )


class StartVariants(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model_id: UUID = Field(description="A turned-on model that answers in the structured form.")
    groups: list[VariantGroup] = Field(min_length=1, max_length=10)
    instruction: str = Field(default="", max_length=500, description="Plain text, optional.")


class VariantOut(BaseModel):
    item_no: int
    question_type: str
    difficulty: int | None
    state: Literal["PENDING", "RUNNING", "PROPOSED", "DROPPED", "FAILED", "APPLIED"]
    reason: str | None = Field(description="Why it was dropped or failed, as a code.")
    content: dict[str, Any] | None = Field(
        description="The proposed question (labels copied from the source); null until proposed."
    )
    cost_usd: str | None
    created_question_id: UUID | None


class VariantRequestOut(BaseModel):
    id: UUID
    question_id: UUID
    source_version_number: int
    state: Literal["QUEUED", "RUNNING", "DONE", "PARTIAL", "FAILED", "CANCELLED"]
    instruction: str
    proposed: int
    dropped: dict[str, int] = Field(description="How many were dropped, by reason.")
    cost_usd: str
    error_code: str | None = Field(description="Why the request stopped early, if it did.")
    created_at: datetime
    finished_at: datetime | None
    variants: list[VariantOut]


class ApplyVariants(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[int] = Field(min_length=1, max_length=10, description="The variants to keep.")


class AppliedOut(BaseModel):
    item_no: int
    status: Literal["APPLIED", "OUT_OF_DATE", "NEEDS_REVIEW", "NOT_PROPOSED"] = Field(
        description="`OUT_OF_DATE`: the question changed since the variants were made, ask again."
    )
    question_id: UUID | None = Field(description="The draft made (yours, private until submitted).")
    code: str | None


class AppliedVariantsOut(BaseModel):
    results: list[AppliedOut]
    request: VariantRequestOut


class VariantEstimate(BaseModel):
    variants: int
    estimate_usd: str | None = Field(
        description="The most it could cost, US dollars (each variant's longest allowed answer);"
        " null when the model's price is unknown."
    )
    request: VariantRequestOut | None = Field(description="The request started; null on a dry run.")


def _money(value: Any) -> str | None:
    return None if value is None else format(value, "f")


def _out(row: VariantRequest, items: list[VariantItem]) -> VariantRequestOut:
    return VariantRequestOut(
        id=row.id,
        question_id=row.source_master_id,
        source_version_number=row.source_version_number,
        state=row.state,
        instruction=row.instruction,
        proposed=row.proposed,
        dropped=dict(row.dropped or {}),
        cost_usd=format(row.cost_usd, "f"),
        error_code=row.error_code,
        created_at=row.created_at,
        finished_at=row.finished_at,
        variants=[
            VariantOut(
                item_no=item.item_no,
                question_type=item.question_type,
                difficulty=item.difficulty,
                state=item.state,
                reason=item.reason,
                content=item.content if item.state in ("PROPOSED", "APPLIED") else None,
                cost_usd=_money(item.cost_usd),
                created_question_id=item.created_question_id,
            )
            for item in items
        ],
    )


@router.post(
    "/questions/{question_id}/variant-requests",
    summary="Ask the AI for variants of a question, or see the cost first (H-11)",
    description="Up to 10 variants in all, in groups of how many, which format and which"
    " difficulty, with one optional instruction. With `dry_run=true` (the default) nothing starts"
    " and the answer is the most it could cost. Otherwise one model call per variant runs in the"
    " background, charged to you; each answer is checked and becomes a proposal or is dropped with"
    " a reason. Nothing is created until you apply a proposal. One request per question at a time."
    " Written to the audit log.",
    responses={
        **_DENIED,
        **_NOT_FOUND,
        409: {"description": "`VARIANTS_ALREADY_GOING`, or the model cannot be used"},
        422: {"description": "The groups, format, difficulty or instruction are not allowed"},
    },
)
def start_variants(
    question_id: UUID,
    body: StartVariants,
    request: Request,
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
    dry_run: Annotated[bool, Query(description="Only show the cost.")] = True,
) -> VariantEstimate:
    groups = [variants.Group(g.count, g.question_type, g.difficulty) for g in body.groups]
    with database.transaction(principal.tenant_context) as session:
        estimate, row = variants.start_variants(
            session,
            principal,
            question_id,
            model_id=body.model_id,
            groups=groups,
            instruction=body.instruction,
            dry_run=dry_run,
            request_id=request.state.request_id,
        )
        started = None
        if row is not None:
            found, items = variants.get_request(session, principal, row.id)
            started = _out(found, items)
    return VariantEstimate(
        variants=estimate.variants, estimate_usd=_money(estimate.estimate_usd), request=started
    )


@router.get(
    "/variant-requests/{request_id}",
    summary="A variant request: its state, cost and proposals (H-11)",
    description="The person who asked, and admins. Ask again to follow it while it runs.",
    responses=_NOT_FOUND,
)
def get_variant_request(
    request_id: UUID,
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
) -> VariantRequestOut:
    with database.transaction(principal.tenant_context) as session:
        row, items = variants.get_request(session, principal, request_id)
        return _out(row, items)


@router.post(
    "/variant-requests/{request_id}/cancel",
    summary="Stop a variant request (H-11)",
    description="The variants not yet asked for are not asked for; the one being asked finishes."
    " Harmless when it has ended.",
    responses=_NOT_FOUND,
)
def cancel_variant_request(
    request_id: UUID,
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
) -> VariantRequestOut:
    with database.transaction(principal.tenant_context) as session:
        variants.cancel_request(session, principal, request_id)
        row, items = variants.get_request(session, principal, request_id)
        return _out(row, items)


@router.post(
    "/variant-requests/{request_id}/apply",
    summary="Keep variants: each becomes a draft question of yours (H-11)",
    description="The person who asked, or an admin. Each variant ticked becomes a new draft"
    " question of yours with the source's labels, linked to the source as a variant. Nothing is"
    " submitted or published. Keeping one twice returns the draft made the first time. If the"
    " question changed since the variants were made, they are `OUT_OF_DATE`: ask again.",
    responses={**_NOT_FOUND, 422: {"description": "No variant ticked, or one ticked twice"}},
)
def apply_variants(
    request_id: UUID,
    body: ApplyVariants,
    request: Request,
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
) -> AppliedVariantsOut:
    with database.transaction(principal.tenant_context) as session:
        done = variants.apply_variants(
            session,
            principal,
            request_id,
            body.items,
            http_request_id=request.state.request_id,
        )
        row, items = variants.get_request(session, principal, request_id)
        return AppliedVariantsOut(
            results=[
                AppliedOut(
                    item_no=d.item_no,
                    status=d.status,
                    question_id=d.question_id,
                    code=d.code,
                )
                for d in done
            ],
            request=_out(row, items),
        )
