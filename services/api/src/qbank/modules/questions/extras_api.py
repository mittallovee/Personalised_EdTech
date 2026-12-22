"""Routes for the extras of a question: labels, flags and working notes (M14 14c, L-02)."""

from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, ConfigDict, Field

from qbank.core.auth import CurrentPrincipal
from qbank.core.db import Database, get_database
from qbank.core.permissions import Action, require
from qbank.modules.questions import extras, extras_filter
from qbank.modules.questions.extras_registry import (
    FLAG_PREFIX,
    FREE_NAMESPACES,
    LABELS,
    MAX_VALUE_BYTES,
)

router = APIRouter(prefix="/api/v1/questions", tags=["questions"])

_ERRORS: dict[int | str, dict[str, Any]] = {
    403: {
        "description": "Only admins and the Owner may read or change extras (`PERMISSION_DENIED`)"
    },
    404: {"description": "No such question in this coaching, or no such extra (`NOT_FOUND`)"},
    422: {
        "description": "An unknown key (`EXTRA_KEY_UNKNOWN`), a malformed key"
        " (`EXTRA_KEY_INVALID`),"
        " a value of the wrong shape (`EXTRA_VALUE_INVALID`) or one over 4 KB"
        " (`EXTRA_VALUE_TOO_LARGE`)"
    },
}


class ExtraOut(BaseModel):
    key: str
    value: Any = Field(
        description="JSON: its shape depends on the key (registered label, flag or note)"
    )
    source: str = Field(description="`PERSON`, `LOADER` or `AI`")
    batch_id: UUID | None = None
    set_by: UUID | None = None
    set_at: datetime


class ExtrasOut(BaseModel):
    data: list[ExtraOut]


class ExtraIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: Any = Field(description="The new value; `null` is refused, use DELETE to remove a note")


def _out(extra: extras.Extra) -> ExtraOut:
    return ExtraOut(
        key=extra.key,
        value=extra.value,
        source=extra.source,
        batch_id=extra.batch_id,
        set_by=extra.set_by,
        set_at=extra.set_at,
    )


@router.get(
    "/{question_id}/extras",
    summary="The extras of a question (L-02)",
    description="Registered labels, flags (`flag.*`) and working notes (`src.*`, `qc.*`, `tmp.*`),"
    " in key order. They sit outside the question's text.",
    responses=_ERRORS,
)
def list_extras(
    question_id: UUID,
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
) -> ExtrasOut:
    with database.transaction(principal.tenant_context) as session:
        return ExtrasOut(
            data=[_out(e) for e in extras.list_extras(session, principal, question_id)]
        )


@router.put(
    "/{question_id}/extras/{key}",
    summary="Set one extra of a question (L-02)",
    description="Replaces the value if the key is set. The change is audited with the old and new"
    " value. Changing an extra never changes the question's text or its ETag.",
    responses=_ERRORS,
)
def put_extra(
    question_id: UUID,
    key: str,
    body: ExtraIn,
    principal: CurrentPrincipal,
    request: Request,
    database: Annotated[Database, Depends(get_database)],
) -> ExtraOut:
    with database.transaction(principal.tenant_context) as session:
        return _out(
            extras.put_extra(
                session,
                principal,
                question_id,
                key,
                body.value,
                request_id=request.state.request_id,
            )
        )


@router.delete(
    "/{question_id}/extras/{key}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete one extra of a question (L-02)",
    description="404 `EXTRA_NOT_FOUND` if the question has no such extra. Audited.",
    responses=_ERRORS,
)
def delete_extra(
    question_id: UUID,
    key: str,
    principal: CurrentPrincipal,
    request: Request,
    database: Annotated[Database, Depends(get_database)],
) -> None:
    with database.transaction(principal.tenant_context) as session:
        extras.delete_extra(
            session, principal, question_id, key, request_id=request.state.request_id
        )


bulk_router = APIRouter(prefix="/api/v1/question-extras", tags=["questions"])


class DeleteByFilterIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str = Field(description="The extra to remove, for example `flag.tags_unreviewed`")
    extra: list[str] = Field(default_factory=list, description="`key:value` filters")
    has_extra: list[str] = Field(default_factory=list)
    flag: list[str] = Field(default_factory=list)
    no_flag: list[str] = Field(default_factory=list)
    dry_run: bool = Field(
        default=True, description="Only count; change nothing. Send `false` with `confirm_count`"
    )
    confirm_count: int | None = Field(
        default=None, description="The count a dry run gave, repeated to go ahead"
    )


class DeleteByFilterOut(BaseModel):
    key: str
    count: int = Field(description="Questions that matched and had the key")
    sample: list[str] = Field(description="Codes of up to 5 of them")
    deleted: bool


@bulk_router.post(
    "/delete",
    summary="Delete one extra from every question that matches a filter (L-02)",
    description="Needs at least one filter (`EXTRA_FILTER_REQUIRED`). The default is a dry run"
    " that counts and shows a sample; a real run must repeat the count (`confirm_count`), and"
    " answers 409 `EXTRA_COUNT_MISMATCH` with the current count if it changed. One audit event.",
    responses={**_ERRORS, 409: {"description": "The count changed (`EXTRA_COUNT_MISMATCH`)"}},
)
def delete_by_filter(
    body: DeleteByFilterIn,
    principal: CurrentPrincipal,
    request: Request,
    database: Annotated[Database, Depends(get_database)],
) -> DeleteByFilterOut:
    require(principal, Action.MANAGE_QUESTION_EXTRAS)  # before the filter, so a 403 says nothing
    filter_ = extras_filter.parse(body.extra, body.has_extra, body.flag, body.no_flag)
    with database.transaction(principal.tenant_context) as session:
        result = extras.delete_where(
            session,
            principal,
            body.key,
            filter_,
            dry_run=body.dry_run,
            confirm_count=body.confirm_count,
            request_id=request.state.request_id,
        )
    return DeleteByFilterOut(
        key=result.key, count=result.count, sample=result.sample, deleted=result.deleted
    )


class LabelOut(BaseModel):
    key: str
    kind: str = Field(description="`INT`, `ENUM`, `TEXT` or `TAGS`")
    meaning: str
    low: int | None = Field(default=None, description="`INT`: the smallest whole number allowed")
    high: int | None = Field(
        default=None,
        description="`INT`: the largest; `TEXT`: most characters; `TAGS`: most tags",
    )
    allowed: list[str] = Field(default_factory=list, description="`ENUM`: the allowed values")
    copied: bool = Field(description="Travels with the question when it is copied")


class RegistryOut(BaseModel):
    labels: list[LabelOut]
    flag_prefix: str = Field(description="Keys that start with this are flags")
    free_namespaces: list[str] = Field(description="Prefixes for free working notes")
    max_value_bytes: int


@bulk_router.get(
    "/registry",
    summary="The registered labels and the key rules (L-02)",
    description="What the Extras panel needs to draw a proper field for each label.",
    responses={403: _ERRORS[403]},
)
def registry(principal: CurrentPrincipal) -> RegistryOut:
    require(principal, Action.MANAGE_QUESTION_EXTRAS)
    return RegistryOut(
        labels=[
            LabelOut(
                key=label.key,
                kind=label.kind.value,
                meaning=label.meaning,
                low=label.low if label.kind.value == "INT" else None,
                high=label.high if label.kind.value != "ENUM" else None,
                allowed=list(label.allowed),
                copied=label.copied,
            )
            for label in LABELS.values()
        ],
        flag_prefix=FLAG_PREFIX,
        free_namespaces=list(FREE_NAMESPACES),
        max_value_bytes=MAX_VALUE_BYTES,
    )


class TagsOut(BaseModel):
    data: list[str] = Field(description="Tags already used in this coaching, most used first")


@bulk_router.get(
    "/tags",
    summary="Tags already used under a tags label (L-02)",
    description="For the suggestions on the Extras panel. 422 `EXTRA_KEY_UNKNOWN` if the key is"
    " not a registered label that holds tags.",
    responses=_ERRORS,
)
def used_tags(
    key: str,
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
) -> TagsOut:
    with database.transaction(principal.tenant_context) as session:
        return TagsOut(data=extras.used_tags(session, principal, key))
