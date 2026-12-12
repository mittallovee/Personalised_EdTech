"""Routes of template numericals (Q-08)."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field

from qbank.core.auth import CurrentPrincipal
from qbank.core.db import Database, get_database
from qbank.modules.questions import templates
from qbank.modules.questions.models import QuestionTemplate

router = APIRouter(prefix="/api/v1/questions", tags=["questions"])

_ERRORS: dict[int | str, dict[str, Any]] = {
    404: {"description": "No such question or template"},
    422: {"description": "`TEMPLATE_INVALID`: the message says what to fix"},
}
_NUMBER = Field(max_length=30, description="A decimal number as text.")


class NumericVariable(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(pattern=r"^[a-z][a-z0-9_]{0,15}$")
    minimum: str = _NUMBER
    maximum: str = _NUMBER
    step: str = _NUMBER


class NumericTemplateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    variables: list[NumericVariable] = Field(min_length=1, max_length=templates.MOST_VARIABLES)
    formula: str = Field(min_length=1, max_length=200, description="For example `u + a * t`.")


class NumericTemplateOut(BaseModel):
    template: NumericTemplateIn | None


class GenerateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    count: int = Field(ge=1, le=templates.MOST_VERSIONS)
    seed: int = Field(ge=0, le=2**31, description="The same seed gives the same versions.")
    create: bool = Field(default=False, description="Make drafts; otherwise only preview.")


class NumericVersionOut(BaseModel):
    values: dict[str, str]
    answer: str
    stem: list[dict[str, Any]]
    question_id: UUID | None = Field(description="Set when a draft was made.")
    code: str | None


class NumericVersionsOut(BaseModel):
    versions: list[NumericVersionOut] = Field(description="Fewer than asked if the ranges run out.")


def _template(row: QuestionTemplate | None) -> NumericTemplateOut:
    if row is None:
        return NumericTemplateOut(template=None)
    return NumericTemplateOut(
        template=NumericTemplateIn(
            variables=[NumericVariable(**v) for v in row.variables], formula=row.formula
        )
    )


@router.get("/{question_id}/template", summary="A question's template (Q-08)", responses=_ERRORS)
def get_template(
    question_id: UUID,
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
) -> NumericTemplateOut:
    with database.transaction(principal.tenant_context) as session:
        return _template(templates.get_template(session, principal, question_id))


@router.put(
    "/{question_id}/template",
    summary="Save the value ranges and answer formula of a template (Q-08)",
    description="The question's text holds `[[name]]` where a value goes, and may use"
    " `[[answer]]` in the solution.",
    responses=_ERRORS,
)
def put_template(
    question_id: UUID,
    body: NumericTemplateIn,
    request: Request,
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
) -> NumericTemplateOut:
    with database.transaction(principal.tenant_context) as session:
        return _template(
            templates.save_template(
                session,
                principal,
                question_id,
                [templates.Variable(**v.model_dump()) for v in body.variables],
                body.formula,
                request_id=request.state.request_id,
            )
        )


@router.post(
    "/{question_id}/template/versions",
    summary="Preview or make versions of a template (Q-08)",
    responses=_ERRORS,
)
def make_versions(
    question_id: UUID,
    body: GenerateIn,
    request: Request,
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
) -> NumericVersionsOut:
    with database.transaction(principal.tenant_context) as session:
        made = templates.generate(
            session,
            principal,
            question_id,
            count=body.count,
            seed=body.seed,
            create=body.create,
            request_id=request.state.request_id,
        )
    return NumericVersionsOut(
        versions=[
            NumericVersionOut(
                values=version.values,
                answer=version.answer,
                stem=version.content.get("stem") or [],
                question_id=question_id_made,
                code=code,
            )
            for version, question_id_made, code in made
        ]
    )
