"""Routes of the two-model answer check (Q-01)."""

from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from qbank.core.auth import CurrentPrincipal
from qbank.core.db import Database, get_database
from qbank.modules.ai import checks

router = APIRouter(prefix="/api/v1", tags=["ai"])

_DENIED: dict[int | str, dict[str, Any]] = {
    403: {"description": "`PERMISSION_DENIED`"},
    404: {"description": "No such question or check"},
}


class CheckRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model_ids: tuple[UUID, UUID] = Field(description="Two different enabled models.")


class ResolveCheck(BaseModel):
    model_config = ConfigDict(extra="forbid")
    note: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


class ModelAnswer(BaseModel):
    model: str
    answer: dict[str, Any] | None = Field(description="Null when the run failed.")
    agrees: bool | None = Field(description="With the stored key. Null when there is no answer.")


class AnswerCheckOut(BaseModel):
    id: UUID
    question_id: UUID
    outcome: str = Field(description="`AGREES`, `DISAGREES` or `UNFINISHED` (a model failed).")
    key: dict[str, Any] = Field(description="The stored answer when it was checked.")
    answers: list[ModelAnswer]
    question_changed: bool = Field(description="The question was edited after this check.")
    resolved_at: datetime | None
    resolution_note: str | None
    created_at: datetime


class AnswerChecksOut(BaseModel):
    data: list[AnswerCheckOut]


def _out(view: checks.CheckView) -> AnswerCheckOut:
    check = view.check
    return AnswerCheckOut(
        id=check.id,
        question_id=check.question_id,
        outcome=check.outcome,
        key=check.detail["key"],
        answers=[ModelAnswer(**answer) for answer in check.detail["answers"]],
        question_changed=view.changed_since,
        resolved_at=check.resolved_at,
        resolution_note=check.resolution_note,
        created_at=check.created_at,
    )


@router.post(
    "/questions/{question_id}/answer-checks",
    summary="Have two models solve a question and compare with its key (Q-01)",
    description="Costs two solve runs. Neither model sees the stored answer, nothing in the"
    " question changes, and a disagreement is listed for reviewers until one closes it.",
    status_code=status.HTTP_201_CREATED,
    responses={
        **_DENIED,
        409: {"description": "A model, key or budget cannot be used"},
        422: {"description": "`AI_CHECK_NEEDS_KEY`, `AI_CHECK_NEEDS_TWO_MODELS`"},
    },
)
def create_check(
    question_id: UUID,
    body: CheckRequest,
    request: Request,
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
) -> AnswerCheckOut:
    return _out(
        checks.check_answer(
            database,
            principal,
            request.app.state.ai_keyring,
            request.app.state.ai_providers,
            question_id=question_id,
            model_ids=body.model_ids,
            request_id=request.state.request_id,
        )
    )


@router.get(
    "/answer-checks",
    summary="Answers that disagree with the key and are not closed (Q-01)",
    description="For people who may see the review queue. The newest 100.",
    responses=_DENIED,
)
def list_checks(
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
) -> AnswerChecksOut:
    with database.transaction(principal.tenant_context) as session:
        return AnswerChecksOut(data=[_out(v) for v in checks.list_open(session, principal)])


@router.post(
    "/answer-checks/{check_id}/resolve",
    summary="Close a disagreement after looking at it (Q-01)",
    responses={**_DENIED, 409: {"description": "`AI_CHECK_CLOSED`"}},
)
def resolve_check(
    check_id: UUID,
    body: ResolveCheck,
    request: Request,
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
) -> AnswerCheckOut:
    with database.transaction(principal.tenant_context) as session:
        return _out(
            checks.resolve(
                session, principal, check_id, body.note, request_id=request.state.request_id
            )
        )
