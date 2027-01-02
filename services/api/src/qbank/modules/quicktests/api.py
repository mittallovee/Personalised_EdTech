"""M14 14i. Routes of the quick test builder; all answer 404 until `test_builder` is on."""

from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from qbank.core.auth import CurrentPrincipal
from qbank.core.db import Database, get_database
from qbank.core.errors import Conflict, ValidationFailed
from qbank.core.flags import require_flag
from qbank.modules.questions.public import paper_texts, source_counts
from qbank.modules.quicktests import service, word
from qbank.modules.quicktests.blueprint import Band
from qbank.modules.quicktests.models import QuickTest, QuickTestItem
from qbank.modules.quicktests.paper import (
    MOST_QUESTIONS,
    Chosen,
    Group,
    PaperPick,
    Recipe,
    Row,
    draw_paper,
    swap_one,
)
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


# --- M15 15a: a paper from a pattern ----------------------------------------------------------


class RowIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question_type: str = Field(pattern=_QUESTION_TYPE)
    count: int = Field(ge=0, le=MOST_QUESTIONS, description="How many in each subject group.")
    marks_correct: int = Field(default=4, ge=0, le=20)
    marks_wrong: int = Field(default=-1, ge=-20, le=0)
    attempt: int | None = Field(
        default=None,
        ge=1,
        le=MOST_QUESTIONS,
        description="How many of them a student answers, at most ``count``. None: all.",
    )


class GroupIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    subject_ids: list[UUID] = Field(
        min_length=1, max_length=4, description="One subject, for one class or both."
    )
    chapter_ids: list[UUID] = Field(
        default_factory=list, max_length=100, description="None: the full syllabus."
    )
    chapter_counts: dict[UUID, Annotated[int, Field(ge=0, le=MOST_QUESTIONS)]] = Field(
        default_factory=dict,
        max_length=100,
        description="Numbers typed for some chapters; the others share the rest.",
    )


class MixIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    easy: int = Field(ge=0, le=100)
    middle: int = Field(ge=0, le=100)
    hard: int = Field(ge=0, le=100)


class PatternIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rows: list[RowIn] = Field(min_length=1, max_length=12, description="In paper order.")
    groups: list[GroupIn] = Field(min_length=1, max_length=4, description="In paper order.")
    mix: MixIn | None = Field(
        default=None, description="Percent easy (1-3), middle (4-6), hard (7-10). None: any."
    )
    sources: list[Annotated[str, Field(min_length=1, max_length=200)]] = Field(
        default_factory=list, max_length=60, description="None: any source."
    )
    leave_out_used: bool = Field(default=True, description="Leave out questions of saved tests.")
    other_chapters: bool = Field(
        default=False, description="A short place may take from another chosen chapter."
    )
    near_difficulty: bool = Field(
        default=False, description="A short place may take from a nearby difficulty."
    )
    language: str | None = Field(default=None, max_length=10)
    seed: int | None = Field(default=None, ge=0, le=2**31)


class ChosenIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    group: int = Field(ge=0, le=3)
    row: int = Field(ge=0, le=11)
    master_id: UUID


class SavePatternIn(PatternIn):
    name: str = Field(min_length=1, max_length=120)
    total_minutes: int | None = Field(default=None, ge=1, le=600)
    picks: list[ChosenIn] | None = Field(
        default=None,
        max_length=MOST_QUESTIONS,
        description="The previewed paper, in order, after swaps and removals. Checked again."
        " None: draw it now (refused while anything is short).",
    )


class SwapIn(PatternIn):
    group: int = Field(ge=0, le=3)
    row: int = Field(ge=0, le=11)
    chapter_id: UUID
    band: Literal["EASY", "MIDDLE", "HARD", "ANY"]
    avoid: list[UUID] = Field(
        default_factory=list,
        max_length=MOST_QUESTIONS * 3,
        description="The paper's questions and those swapped out before: none of these comes back.",
    )


class PaperQuestionsIn(BaseModel):
    master_ids: list[UUID] = Field(min_length=1, max_length=MOST_QUESTIONS)


class PaperQuestionOut(BaseModel):
    master_id: UUID
    code: str
    content: dict[str, Any] = Field(description="The question's blocks and answer, no solution.")
    passage: list[dict[str, Any]] | None = Field(description="The passage it sits under, if any.")


class PatternPickOut(BaseModel):
    position: int
    group: int
    row: int
    master_id: UUID
    code: str
    question_type: str
    chapter_id: UUID
    difficulty: int | None
    band: str
    marks_correct: int
    marks_wrong: int
    borrowed: str | None = Field(description="OTHER_CHAPTER or NEAR_DIFFICULTY, when it was.")
    wanted_chapter_id: UUID | None


class ShortageOut(BaseModel):
    group: int
    row: int
    chapter_id: UUID
    band: str
    short: int


class ShareOut(BaseModel):
    group: int
    chapter_id: UUID
    share: int
    in_bank: int


class PatternDrawOut(BaseModel):
    seed: int
    picks: list[PatternPickOut]
    shortages: list[ShortageOut] = Field(description="Places the bank could not fill.")
    shares: list[ShareOut] = Field(description="How many questions each chapter was given.")


class QuestionSourceOut(BaseModel):
    name: str
    questions: int


def _recipe(body: PatternIn) -> Recipe:
    import secrets

    mix = (body.mix.easy, body.mix.middle, body.mix.hard) if body.mix else None
    if mix is not None and sum(mix) != 100:
        raise ValidationFailed(
            "The difficulty mix must add up to 100.", code="TEST_PATTERN_INVALID"
        )
    if any(r.attempt is not None and r.attempt > r.count for r in body.rows):
        raise ValidationFailed(
            "A section cannot ask students to answer more questions than it has.",
            code="TEST_PATTERN_INVALID",
        )
    return Recipe(
        rows=tuple(
            Row(r.question_type, r.count, r.marks_correct, r.marks_wrong, r.attempt)
            for r in body.rows
        ),
        groups=tuple(
            Group(tuple(g.subject_ids), tuple(g.chapter_ids), dict(g.chapter_counts))
            for g in body.groups
        ),
        seed=body.seed if body.seed is not None else secrets.randbelow(2**31),
        mix=mix,
        sources=tuple(body.sources),
        leave_out_used=body.leave_out_used,
        other_chapters=body.other_chapters,
        near_difficulty=body.near_difficulty,
        language=body.language,
    )


@router.get("/sources", summary="The question sources to choose from, most questions first")
def sources(
    principal: CurrentPrincipal,
    _flag: BuilderOn,
    database: Annotated[Database, Depends(get_database)],
) -> list[QuestionSourceOut]:
    with database.transaction(principal.tenant_context) as session:
        return [
            QuestionSourceOut(name=n, questions=c) for n, c in source_counts(session, principal)
        ]


@router.post(
    "/pattern/questions",
    summary="The text of previewed questions, as the paper would print them",
    description="A read, as POST because the list can be long. Questions that are not published"
    " in this coaching are left out.",
    responses=_ERRORS,
)
def pattern_questions(
    body: PaperQuestionsIn,
    principal: CurrentPrincipal,
    _flag: BuilderOn,
    database: Annotated[Database, Depends(get_database)],
) -> list[PaperQuestionOut]:
    with database.transaction(principal.tenant_context) as session:
        found = paper_texts(session, principal, body.master_ids)
    return [
        PaperQuestionOut(master_id=q.master_id, code=q.code, content=q.content, passage=q.passage)
        for q in found
    ]


@router.post(
    "/pattern/draw",
    summary="See the paper a pattern would give, with what is short, without saving",
    responses=_ERRORS,
)
def draw_pattern(
    body: PatternIn,
    principal: CurrentPrincipal,
    _flag: BuilderOn,
    database: Annotated[Database, Depends(get_database)],
) -> PatternDrawOut:
    recipe = _recipe(body)
    with database.transaction(principal.tenant_context) as session:
        drawn = draw_paper(session, principal, recipe)
    return PatternDrawOut(
        seed=recipe.seed,
        picks=[_pick_out(n, p) for n, p in enumerate(drawn.picks, 1)],
        shortages=[
            ShortageOut(
                group=s.group, row=s.row, chapter_id=s.chapter_id, band=s.band.value, short=s.short
            )
            for s in drawn.shortages
        ],
        shares=[
            ShareOut(group=s.group, chapter_id=s.chapter_id, share=s.share, in_bank=s.in_bank)
            for s in drawn.shares
        ],
    )


def _pick_out(position: int, p: PaperPick) -> PatternPickOut:
    return PatternPickOut(
        position=position,
        group=p.group,
        row=p.row,
        master_id=p.master_id,
        code=p.code,
        question_type=p.question_type,
        chapter_id=p.chapter_id,
        difficulty=p.difficulty,
        band=p.band.value,
        marks_correct=p.marks_correct,
        marks_wrong=p.marks_wrong,
        borrowed=p.borrowed.value if p.borrowed else None,
        wanted_chapter_id=p.wanted_chapter_id,
    )


@router.post(
    "/pattern/swap",
    summary="Another question for one place: same chapter, type and difficulty band",
    responses={
        **_ERRORS,
        409: {"description": "`TEST_NO_OTHER_QUESTION`: the bank has no other one"},
    },
)
def swap(
    body: SwapIn,
    principal: CurrentPrincipal,
    _flag: BuilderOn,
    database: Annotated[Database, Depends(get_database)],
) -> PatternPickOut:
    recipe = _recipe(body)
    with database.transaction(principal.tenant_context) as session:
        found = swap_one(
            session,
            principal,
            recipe,
            group=body.group,
            row=body.row,
            chapter_id=body.chapter_id,
            band=Band(body.band),
            avoid=body.avoid,
        )
    if found is None:
        raise Conflict(
            "The bank has no other question for this place.", code="TEST_NO_OTHER_QUESTION"
        )
    return _pick_out(0, found)


@router.post(
    "/pattern",
    status_code=201,
    summary="Draw a paper from a pattern and save it",
    responses=_ERRORS,
)
def create_pattern(
    body: SavePatternIn,
    request: Request,
    principal: CurrentPrincipal,
    _flag: BuilderOn,
    database: Annotated[Database, Depends(get_database)],
) -> TestOut:
    recipe = _recipe(body)
    with database.transaction(principal.tenant_context) as session:
        test, items = service.save_pattern(
            session,
            principal,
            body.name.strip(),
            recipe,
            total_minutes=body.total_minutes,
            request_id=request.state.request_id,
            chosen=None
            if body.picks is None
            else [Chosen(p.group, p.row, p.master_id) for p in body.picks],
        )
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
    "/{test_id}/word",
    summary="The paper as a Word file, the same as the print page (M15 15e)",
    response_class=Response,
    responses={
        200: {"content": {word.DOCX: {}}, "description": "The Word file"},
        503: {"description": "`WORD_UNAVAILABLE`: the Word file could not be made just now"},
        **_ERRORS,
    },
)
def word_file(
    test_id: UUID,
    request: Request,
    principal: CurrentPrincipal,
    _flag: BuilderOn,
    database: Annotated[Database, Depends(get_database)],
    solutions: Annotated[bool, Query(description="Add the detailed solutions at the end.")] = False,
    solutions_only: Annotated[bool, Query(description="The solutions booklet alone.")] = False,
) -> Response:
    with database.transaction(principal.tenant_context) as session:
        test, _ = service.get(session, principal, test_id)
        name = test.name
        page = service.print_page(
            session,
            principal,
            request.app.state.storage,
            test_id,
            solutions=solutions,
            solutions_only=solutions_only,
        )
    kind = "solutions" if solutions_only else "paper-with-solutions" if solutions else "paper"
    return Response(
        content=word.to_docx(page),
        media_type=word.DOCX,
        headers={
            "Content-Disposition": f'attachment; filename="{word.file_name(name, kind)}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )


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
    solutions_only: Annotated[
        bool, Query(description="The solutions booklet alone (M15 15d).")
    ] = False,
) -> Response:
    with database.transaction(principal.tenant_context) as session:
        page = service.print_page(
            session,
            principal,
            request.app.state.storage,
            test_id,
            solutions=solutions,
            solutions_only=solutions_only,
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
