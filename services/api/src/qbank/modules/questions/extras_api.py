"""Routes for the extras of a question: labels, flags and working notes (M14 14c, L-02)."""

from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, ConfigDict, Field

from qbank.core.auth import CurrentPrincipal
from qbank.core.db import Database, get_database
from qbank.modules.questions import extras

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
    " oldest key first. They sit outside the question's text.",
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
