"""M14 14i. Routes of the quick test builder; all answer 404 until `test_builder` is on."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from qbank.core.auth import CurrentPrincipal
from qbank.core.db import Database, get_database
from qbank.core.flags import require_flag
from qbank.modules.quicktests import service
from qbank.modules.quicktests.models import QuickTest, QuickTestItem
from qbank.modules.search.public import DrawSpec

router = APIRouter(prefix="/api/v1/quick-tests", tags=["quick-tests"])

# A parameter, placed after the principal, so sign-in and the second-factor gate answer first: an
# unauthenticated or half-signed-in caller gets 401 or 403, never a 404 that depends on a flag.
BuilderOn = Annotated[None, Depends(require_flag("test_builder"))]

_ERRORS: dict[int | str, dict[str, Any]] = {
    404: {"description": "No such test, or the feature is off"},
    422: {"description": "`BANK_TOO_SMALL`: `details.short` says which type and by how many"},
}
_QUESTION_TYPE = r"^[A-Z_]{2,40}$"


class MarksIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    correct: int = Field(ge=0, le=20)
    wrong: int = Field(ge=-20, le=0)


class BuildIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=120)
    per_type: dict[Annotated[str, Field(pattern=_QUESTION_TYPE)], int] = Field(
        min_length=1, max_length=12, description="How many of each question type, in paper order."
    )
    subject_ids: list[UUID] = Field(default_factory=list, max_length=20)
    chapter_ids: list[UUID] = Field(default_factory=list, max_length=100)
    difficulty_min: int | None = Field(default=None, ge=1, le=10)
    difficulty_max: int | None = Field(default=None, ge=1, le=10)
    language: str | None = Field(default=None, max_length=10)
    marks: dict[Annotated[str, Field(pattern=_QUESTION_TYPE)], MarksIn] = Field(
        default_factory=dict, max_length=12, description="Per type; the rest are +4 and -1."
    )
    total_minutes: int | None = Field(default=None, ge=1, le=600)
    seed: int | None = Field(
        default=None, ge=0, le=2**31, description="The same seed gives the same paper."
    )


class PickOut(BaseModel):
    position: int
    master_id: UUID
    code: str
    question_type: str
    marks_correct: int
    marks_wrong: int


class DrawOut(BaseModel):
    seed: int
    picks: list[PickOut]


class TestOut(BaseModel):
    id: UUID
    name: str
    seed: int
    total_minutes: int
    questions: list[PickOut]


class TestRow(BaseModel):
    id: UUID
    name: str
    seed: int


def _spec(body: BuildIn) -> service.Build:
    import secrets

    for type_name, count in body.per_type.items():
        if not 1 <= count <= service.MOST_QUESTIONS:
            raise ValueError(f"Bad count for {type_name}.")
    seed = body.seed if body.seed is not None else secrets.randbelow(2**31)
    return service.Build(
        name=body.name.strip(),
        spec=DrawSpec(
            per_type=dict(body.per_type),
            seed=seed,
            subject_ids=tuple(body.subject_ids),
            chapter_ids=tuple(body.chapter_ids),
            difficulty_min=body.difficulty_min,
            difficulty_max=body.difficulty_max,
            language=body.language,
        ),
        marks={k: (v.correct, v.wrong) for k, v in body.marks.items()},
        total_minutes=body.total_minutes,
    )


def _out(test: QuickTest, items: list[QuickTestItem]) -> TestOut:
    return TestOut(
        id=test.id,
        name=test.name,
        seed=test.seed,
        total_minutes=-(-test.total_seconds // 60),
        questions=[
            PickOut(
                position=i.position,
                master_id=i.master_id,
                code=i.code,
                question_type=i.question_type,
                marks_correct=i.marks_correct,
                marks_wrong=i.marks_wrong,
            )
            for i in items
        ],
    )


@router.post(
    "/draw", summary="See the paper this request would give, without saving", responses=_ERRORS
)
def draw(
    body: BuildIn,
    principal: CurrentPrincipal,
    _flag: BuilderOn,
    database: Annotated[Database, Depends(get_database)],
) -> DrawOut:
    build = _spec(body)
    with database.transaction(principal.tenant_context) as session:
        picks = service.draw(session, principal, build)
    return DrawOut(
        seed=build.spec.seed,
        picks=[
            PickOut(
                position=n,
                master_id=p.master_id,
                code=p.code,
                question_type=p.question_type,
                marks_correct=p.marks_correct,
                marks_wrong=p.marks_wrong,
            )
            for n, p in enumerate(picks, 1)
        ],
    )


@router.post("", status_code=201, summary="Draw and save a test", responses=_ERRORS)
def create(
    body: BuildIn,
    request: Request,
    principal: CurrentPrincipal,
    _flag: BuilderOn,
    database: Annotated[Database, Depends(get_database)],
) -> TestOut:
    build = _spec(body)
    with database.transaction(principal.tenant_context) as session:
        test, items = service.save(session, principal, build, request_id=request.state.request_id)
        return _out(test, items)


@router.get("", summary="Saved tests, newest first")
def list_all(
    principal: CurrentPrincipal,
    _flag: BuilderOn,
    database: Annotated[Database, Depends(get_database)],
) -> list[TestRow]:
    with database.transaction(principal.tenant_context) as session:
        return [
            TestRow(id=t.id, name=t.name, seed=t.seed)
            for t in service.list_tests(session, principal)
        ]


@router.get("/{test_id}", summary="One saved test", responses=_ERRORS)
def read(
    test_id: UUID,
    principal: CurrentPrincipal,
    _flag: BuilderOn,
    database: Annotated[Database, Depends(get_database)],
) -> TestOut:
    with database.transaction(principal.tenant_context) as session:
        test, items = service.get(session, principal, test_id)
        return _out(test, items)


@router.get(
    "/{test_id}/print",
    summary="The paper, then the answer key, ready to print or save as PDF",
    response_class=Response,
    responses={200: {"content": {"text/html": {}}, "description": "The page"}, **_ERRORS},
)
def print_view(
    test_id: UUID,
    request: Request,
    principal: CurrentPrincipal,
    _flag: BuilderOn,
    database: Annotated[Database, Depends(get_database)],
    solutions: Annotated[bool, Query(description="Add the detailed solutions at the end.")] = False,
) -> Response:
    with database.transaction(principal.tenant_context) as session:
        page = service.print_page(
            session, principal, request.app.state.storage, test_id, solutions=solutions
        )
    return Response(
        content=page,
        media_type="text/html; charset=utf-8",
        headers={
            "Content-Security-Policy": (
                "default-src 'none'; img-src data:; style-src 'unsafe-inline'; sandbox"
            ),
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )
