"""Routes for bulk actions on questions (D-17). Included before the single-question routes, so
``bulk`` is never read as a question id."""

from datetime import date
from typing import Annotated, Any, Literal, Self
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator

from qbank.core.auth import CurrentPrincipal, Principal
from qbank.core.db import Database, get_database
from qbank.core.idempotency import IdempotencyKeyHeader
from qbank.core.metrics import BULK_ITEMS
from qbank.modules.questions import bulk
from qbank.modules.questions.metadata import (
    DIFFICULTY_MAX,
    DIFFICULTY_MIN,
    EXAM_YEAR_MAX,
    EXAM_YEAR_MIN,
    MAX_NOTE,
    MAX_SECONDARY_CONCEPTS,
    MAX_SHORT_TEXT,
)

router = APIRouter(prefix="/api/v1/questions/bulk", tags=["questions"])


class BulkItemIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    if_match: str | None = Field(
        None, max_length=40, description="The working revision's ETag (`rev-N`); submit needs it."
    )


class BulkActionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[BulkItemIn] = Field(min_length=1, max_length=bulk.MAX_ITEMS)

    @model_validator(mode="after")
    def _no_repeats(self) -> Self:
        if len({item.id for item in self.items}) != len(self.items):
            raise ValueError("Each question may be listed once.")
        return self


BloomKey = Literal["REMEMBER", "UNDERSTAND", "APPLY", "ANALYZE", "EVALUATE", "CREATE"]


class LabelPatchIn(BaseModel):
    """Only the labels sent are changed; `null` removes one."""

    model_config = ConfigDict(extra="forbid")

    class_id: UUID | None = None
    subject_id: UUID | None = None
    chapter_id: UUID | None = None
    topic_id: UUID | None = None
    subtopic_id: UUID | None = None
    primary_concept_id: UUID | None = None
    secondary_concept_ids: list[UUID] | None = Field(None, max_length=MAX_SECONDARY_CONCEPTS)
    secondary_concepts_mode: Literal["add", "replace"] = "replace"
    difficulty: int | None = Field(None, ge=DIFFICULTY_MIN, le=DIFFICULTY_MAX)
    bloom_level: BloomKey | None = None
    is_pyq: bool | None = None
    exam_id: UUID | None = None
    exam_year: int | None = Field(None, ge=EXAM_YEAR_MIN, le=EXAM_YEAR_MAX)
    exam_date: date | None = None
    exam_shift: str | None = Field(None, min_length=1, max_length=MAX_SHORT_TEXT)
    paper_code: str | None = Field(None, min_length=1, max_length=MAX_SHORT_TEXT)
    source_id: UUID | None = None
    source_note: str | None = Field(None, min_length=1, max_length=MAX_NOTE)

    @model_validator(mode="after")
    def _changes_something(self) -> Self:
        if not self.model_fields_set - {"secondary_concepts_mode"}:
            raise ValueError("Give at least one label to change.")
        return self

    def change(self) -> bulk.LabelChange:
        labels = self.model_dump(
            mode="json", exclude_unset=True, exclude={"secondary_concepts_mode"}
        )
        add: tuple[str, ...] = ()
        if self.secondary_concepts_mode == "add":
            add = tuple(labels.pop("secondary_concept_ids", None) or ())
        return bulk.LabelChange(labels, add)


class BulkLabelsIn(BulkActionIn):
    labels: LabelPatchIn


class BulkItemOut(BaseModel):
    id: UUID
    outcome: bulk.Outcome
    reason: str | None = Field(description="The error code the single action would have given")
    message: str | None
    etag: str | None = Field(
        description="Submit only: the working copy looked at; send it as `if_match` to submit it."
    )


class BulkActionOut(BaseModel):
    dry_run: bool
    ok: int
    skipped: int
    failed: int
    results: list[BulkItemOut] = Field(description="One per item, in the order sent")


_RESPONSES: dict[int | str, dict[str, Any]] = {
    403: {"description": "Your role may not do this (`PERMISSION_DENIED`)"},
    409: {
        "description": "The `Idempotency-Key` was used for a different request"
        " (`IDEMPOTENCY_KEY_REUSED`)"
    },
}

DryRun = Annotated[bool, Query(description="Only say what would happen; change nothing.")]


class _Preview(Exception):
    """Raised inside the transaction so that everything a preview did is rolled back."""

    def __init__(self, results: list[bulk.ItemResult]) -> None:
        super().__init__()
        self.results = results


def _bulk(
    action: bulk.BulkAction,
    body: BulkActionIn,
    principal: Principal,
    request: Request,
    database: Database,
    dry_run: bool,
    key: str | None,
    change: bulk.LabelChange | None = None,
) -> BulkActionOut:
    items = [bulk.Item(item.id, item.if_match) for item in body.items]
    request_id = request.state.request_id
    try:
        with database.transaction(principal.tenant_context) as session:
            if dry_run:
                raise _Preview(
                    bulk.run(
                        session,
                        principal,
                        action,
                        items,
                        request_id=request_id,
                        change=change,
                        preview=True,
                    )
                )
            results = bulk.run_once(
                session,
                principal,
                action,
                items,
                key=key,
                request_id=request_id,
                change=change,
            )
    except _Preview as preview:
        results = preview.results
    else:
        for result in results:
            BULK_ITEMS.labels(action.value, result.outcome.value).inc()
    return BulkActionOut(
        dry_run=dry_run,
        ok=sum(r.outcome is bulk.Outcome.OK for r in results),
        skipped=sum(r.outcome is bulk.Outcome.SKIPPED for r in results),
        failed=sum(r.outcome is bulk.Outcome.FAILED for r in results),
        results=[
            BulkItemOut(
                id=UUID(r.question_id),
                outcome=r.outcome,
                reason=r.reason,
                message=r.message,
                etag=r.etag,
            )
            for r in results
        ],
    )


def _route(action: bulk.BulkAction, summary: str, description: str) -> None:
    def endpoint(
        body: BulkActionIn,
        principal: CurrentPrincipal,
        request: Request,
        database: Annotated[Database, Depends(get_database)],
        dry_run: DryRun = False,
        idempotency_key: Annotated[str | None, IdempotencyKeyHeader] = None,
    ) -> BulkActionOut:
        return _bulk(action, body, principal, request, database, dry_run, idempotency_key)

    endpoint.__name__ = f"bulk_{action.value}_questions"
    router.post(
        f"/{action.value}",
        summary=summary,
        description=f"{description} Up to {bulk.MAX_ITEMS} questions; each is done or refused on"
        " its own, exactly as the single action would. Use `dry_run=true` for a preview.",
        responses=_RESPONSES,
    )(endpoint)


@router.post(
    "/labels",
    summary="Set labels on many questions",
    description=f"Changes only the labels sent, on up to {bulk.MAX_ITEMS} working copies;"
    " `if_match` is not needed. A published question is skipped. A change that would add a"
    " mistake to a question's labels is refused for that question. Use `dry_run=true` for a"
    " preview.",
    responses=_RESPONSES,
)
def bulk_label_questions(
    body: BulkLabelsIn,
    principal: CurrentPrincipal,
    request: Request,
    database: Annotated[Database, Depends(get_database)],
    dry_run: DryRun = False,
    idempotency_key: Annotated[str | None, IdempotencyKeyHeader] = None,
) -> BulkActionOut:
    return _bulk(
        bulk.BulkAction.LABELS,
        body,
        principal,
        request,
        database,
        dry_run,
        idempotency_key,
        body.labels.change(),
    )


_route(
    bulk.BulkAction.SUBMIT,
    "Send many questions for review",
    "Each item needs `if_match`; a preview without it returns the `etag` to send.",
)
_route(bulk.BulkAction.ARCHIVE, "Archive many questions", "Its author or an admin only.")
_route(bulk.BulkAction.RESTORE, "Restore many archived questions", "Its author or an admin only.")
