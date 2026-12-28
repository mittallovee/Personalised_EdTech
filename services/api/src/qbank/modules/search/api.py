import math
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Path, Query, Request
from pydantic import Field
from sqlalchemy.orm import Session

from qbank.core.auth import CurrentPrincipal, Principal
from qbank.core.db import Database, get_database
from qbank.core.errors import MalformedRequest, TooManyRequests
from qbank.core.metrics import RATE_LIMITED
from qbank.core.pagination import DEFAULT_LIMIT, MAX_LIMIT, PageInfo, decode_cursor, encode_cursor
from qbank.core.permissions import Action, is_allowed, require
from qbank.core.ratelimit import SlidingWindowLimiter
from qbank.modules.questions.public import FlagMark, flag_marks, parse_extras_filter
from qbank.modules.search import coverage, service, similar, trends
from qbank.modules.search.families import FamilyStats, family_stats
from qbank.modules.search.models import BankRow
from qbank.modules.search.schemas import (
    BankFlag,
    BankFlagCount,
    BankFlags,
    BankItem,
    BankPage,
    ConceptCount,
    ConceptCounts,
    CoverageCell,
    CoverageConcept,
    CoverageOut,
    SimilarOut,
    SimilarQuestion,
    TrendCount,
    TrendsOut,
    TrendWeight,
    TrendYear,
)

router = APIRouter(prefix="/api/v1/bank", tags=["bank"])

_DENIED: dict[int | str, dict[str, Any]] = {
    403: {"description": "You may not use the bank (`PERMISSION_DENIED`)"}
}
_NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"description": "No such question"}}
_MAX_VALUES = 50
_MAX_CURSOR_LENGTH = 200
_MAX_SEARCH_LENGTH = 200
_Several = Query(max_length=_MAX_VALUES)
_MAX_COUNT = 2_147_483_647  # PostgreSQL integer, including counts on incomplete drafts
_Count = Annotated[int, Field(ge=0, le=_MAX_COUNT)]
_Origin = Literal["ORIGINAL", "MODIFIED", "VARIANT", "TRANSLATION"]


def _items(session: Session, principal: Principal, rows: list[BankRow]) -> list[BankItem]:
    stats = family_stats(session, principal, rows)
    marks = (
        flag_marks(session, [row.master_id for row in rows])
        if is_allowed(principal, Action.MANAGE_QUESTION_EXTRAS)
        else {}
    )
    return [_item(row, stats[row.master_id], marks.get(row.master_id, [])) for row in rows]


def _item(row: BankRow, family: FamilyStats, marks: list[FlagMark]) -> BankItem:
    return BankItem(
        flags=[BankFlag(name=mark.name, blocking=mark.blocking) for mark in marks],
        question_id=row.master_id,
        origin=row.origin,
        family_size=family.size,
        translation_count=family.translations,
        variant_count=family.variants,
        languages=family.languages,
        code=row.code,
        author_id=row.created_by,
        state=row.state,
        version_number=row.version_number,
        archived=row.is_archived,
        has_published=row.has_published,
        has_open_correction=row.has_open_correction,
        question_type=row.question_type,
        language=row.language,
        class_id=row.class_id,
        subject_id=row.subject_id,
        chapter_id=row.chapter_id,
        topic_id=row.topic_id,
        primary_concept_id=row.primary_concept_id,
        concept_ids=list(row.concept_ids),
        difficulty=row.difficulty,
        bloom_level=row.bloom_level,
        is_pyq=row.is_pyq,
        exam_id=row.exam_id,
        exam_year=row.exam_year,
        has_solution=row.has_solution,
        has_video=row.has_video,
        option_count=row.option_count,
        statement_count=row.statement_count,
        list_rows=row.list_rows,
        list_cols=row.list_cols,
        has_picture=row.has_picture,
        char_count=row.char_count,
        preview=row.preview,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


@router.get(
    "/questions",
    summary="The bank: questions with filters and a total (F-01, F-02)",
    description="The most recently changed first. Each question shows the version everyone reads:"
    " the published one if there is one, else the newest. Filters combine with AND; give a filter"
    " several times to match any of its values. `total` counts every match, not only this page."
    " Use `option_count` for choice options (including matching mappings), `statement_count`"
    " for multiple statements and `list_rows` and `list_cols` for left and right matching items."
    " These counts accept repeated exact values. Unknown or inapplicable counts are null."
    " `has_picture` includes images in options and solutions. `char_count_min` and"
    " `char_count_max` are inclusive bounds on normalized search text (up to 20,000 characters)."
    " Family counts include readable members across the live bank and archive. Translation and"
    " variant counts exclude the row itself. Use `has_variants` for a nonzero variant count,"
    " `has_translation=hi` for a published Hindi translation anywhere in the family (including"
    " this row), and `family_size_min` for a minimum including this row. Repeat `origin` to match"
    " ORIGINAL, MODIFIED, VARIANT or TRANSLATION. Languages are distinct and published only."
    " A draft, or a returned question, is listed only to its author, admins and holders of the"
    " edit-others grant; to everyone else it does not exist. `archived=true` lists the archive.",
    responses={
        **_DENIED,
        429: {"description": "Too many searches (`RATE_LIMITED`)"},
        503: {"description": "The search took too long and was stopped (`SEARCH_TIMED_OUT`)"},
    },
)
def list_bank(
    request: Request,
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
    class_id: Annotated[list[UUID] | None, _Several] = None,
    subject_id: Annotated[list[UUID] | None, _Several] = None,
    chapter_id: Annotated[list[UUID] | None, _Several] = None,
    topic_id: Annotated[list[UUID] | None, _Several] = None,
    concept_id: Annotated[
        list[UUID] | None,
        Query(max_length=_MAX_VALUES, description="The main concept or any of the other concepts."),
    ] = None,
    difficulty: Annotated[list[Annotated[int, Field(ge=1, le=10)]] | None, _Several] = None,
    bloom_level: Annotated[
        list[Annotated[str, Field(pattern=r"^[A-Z]{1,20}$")]] | None, _Several
    ] = None,
    question_type: Annotated[
        list[Annotated[str, Field(pattern=r"^[A-Z_]{1,30}$")]] | None, _Several
    ] = None,
    language: Annotated[
        list[Annotated[str, Field(pattern=r"^[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*$", max_length=20)]]
        | None,
        _Several,
    ] = None,
    exam_id: Annotated[list[UUID] | None, _Several] = None,
    exam_year: Annotated[list[Annotated[int, Field(ge=1950, le=2100)]] | None, _Several] = None,
    state: Annotated[
        list[Annotated[str, Field(pattern=r"^[A-Z_]{1,20}$")]] | None, _Several
    ] = None,
    author_id: Annotated[list[UUID] | None, _Several] = None,
    is_pyq: bool | None = None,
    has_solution: bool | None = None,
    has_video: bool | None = None,
    option_count: Annotated[list[_Count] | None, _Several] = None,
    statement_count: Annotated[list[_Count] | None, _Several] = None,
    list_rows: Annotated[list[_Count] | None, _Several] = None,
    list_cols: Annotated[list[_Count] | None, _Several] = None,
    has_picture: bool | None = None,
    char_count_min: Annotated[int | None, Query(ge=0, le=_MAX_COUNT)] = None,
    char_count_max: Annotated[int | None, Query(ge=0, le=_MAX_COUNT)] = None,
    has_variants: bool | None = None,
    has_translation: Annotated[
        str | None, Query(pattern=r"^[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*$", max_length=20)
    ] = None,
    family_size_min: Annotated[int | None, Query(ge=1, le=_MAX_COUNT)] = None,
    origin: Annotated[list[_Origin] | None, _Several] = None,
    extra: Annotated[
        list[str] | None,
        Query(max_length=_MAX_VALUES, description="`key:value` of a label or note (admins only)."),
    ] = None,
    has_extra: Annotated[
        list[str] | None,
        Query(max_length=_MAX_VALUES, description="The question has this extra (admins only)."),
    ] = None,
    flag: Annotated[
        list[str] | None,
        Query(max_length=_MAX_VALUES, description="The flag is set, open or not (admins only)."),
    ] = None,
    no_flag: Annotated[
        list[str] | None,
        Query(max_length=_MAX_VALUES, description="The flag is not set (admins only)."),
    ] = None,
    archived: Annotated[bool, Query(description="List the archive instead.")] = False,
    q: Annotated[
        str | None,
        Query(
            min_length=1,
            max_length=_MAX_SEARCH_LENGTH,
            description="Words to search for in the stem, options and solution. Quotes match a"
            " phrase, `-word` leaves a word out. Results are ranked, exact words first, then close"
            " words (typos); there is no next page, so give `limit` up to 100 and narrow with"
            " filters. Cannot be combined with `cursor`.",
        ),
    ] = None,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
    cursor: Annotated[str | None, Query(max_length=_MAX_CURSOR_LENGTH)] = None,
) -> BankPage:
    if (
        char_count_min is not None
        and char_count_max is not None
        and char_count_min > char_count_max
    ):
        raise MalformedRequest("char_count_min must not exceed char_count_max.")
    if extra or has_extra or flag or no_flag:
        require(principal, Action.MANAGE_QUESTION_EXTRAS)  # before parsing: a 403 says nothing
    extras = parse_extras_filter(extra, has_extra, flag, no_flag)
    filters = service.BankFilters(
        extras=extras,
        class_ids=tuple(class_id or ()),
        subject_ids=tuple(subject_id or ()),
        chapter_ids=tuple(chapter_id or ()),
        topic_ids=tuple(topic_id or ()),
        concept_ids=tuple(concept_id or ()),
        difficulties=tuple(difficulty or ()),
        bloom_levels=tuple(bloom_level or ()),
        question_types=tuple(question_type or ()),
        languages=tuple(language or ()),
        exam_ids=tuple(exam_id or ()),
        exam_years=tuple(exam_year or ()),
        states=tuple(state or ()),
        author_ids=tuple(author_id or ()),
        is_pyq=is_pyq,
        has_solution=has_solution,
        has_video=has_video,
        option_counts=tuple(option_count or ()),
        statement_counts=tuple(statement_count or ()),
        list_rows=tuple(list_rows or ()),
        list_cols=tuple(list_cols or ()),
        has_picture=has_picture,
        char_count_min=char_count_min,
        char_count_max=char_count_max,
        has_variants=has_variants,
        has_translation=has_translation,
        family_size_min=family_size_min,
        origins=tuple(origin or ()),
        archived=archived,
    )
    if q is not None:
        if cursor is not None:
            raise MalformedRequest(
                "A search has no next page. Narrow it with a more specific word or a filter."
            )
        return _search(request, principal, database, filters, q, limit)
    after = decode_cursor(cursor) if cursor is not None else None
    # One snapshot for the count and the page, so `total` is the number of matches of these rows.
    with database.transaction(
        principal.tenant_context, isolation_level="REPEATABLE READ"
    ) as session:
        found = service.list_bank(session, principal, filters, limit=limit, after=after)
        data = _items(session, principal, found.rows)
    next_cursor = (
        encode_cursor(found.rows[-1].updated_at, found.rows[-1].master_id)
        if found.has_more and found.rows
        else None
    )
    return BankPage(
        data=data,
        page=PageInfo(next_cursor=next_cursor, has_more=found.has_more),
        total=found.total,
    )


def _search(
    request: Request,
    principal: CurrentPrincipal,
    database: Database,
    filters: service.BankFilters,
    q: str,
    limit: int,
) -> BankPage:
    # Before any work is done, so a refused search costs nothing. Counted per signed-in person.
    limiter: SlidingWindowLimiter = request.app.state.search_limiter
    wait = limiter.hit(str(principal.user_id))
    if wait > 0:
        RATE_LIMITED.labels("bank_search").inc()
        raise TooManyRequests(
            "You have searched many times in a short while. Please wait a moment.",
            retry_after_seconds=math.ceil(wait),
        )
    timeout_ms: int = request.app.state.settings.search_timeout_ms
    with database.transaction(
        principal.tenant_context, isolation_level="REPEATABLE READ"
    ) as session:
        found = service.search_bank(
            session, principal, filters, q, limit=limit, timeout_ms=timeout_ms
        )
        data = _items(session, principal, found.rows)
    return BankPage(
        data=data,
        page=PageInfo(next_cursor=None, has_more=False),
        total=found.total,
        truncated=found.truncated,
    )


@router.get(
    "/similar",
    summary="Questions close in meaning to one question (F-04, Find similar)",
    description="Closest first, by meaning rather than by words, among the questions you may read"
    " (never archived ones, never the question itself). Each has `closeness` in words; admins also"
    " get the `distance`. Needs an admin to have switched Find similar on (`FIND_SIMILAR_OFF`)"
    " and the question to have been prepared (`EMBEDDING_NOT_READY`, usually a few seconds after a"
    " save). Evidence only: it changes nothing.",
    responses={
        **_DENIED,
        **_NOT_FOUND,
        409: {"description": "`FIND_SIMILAR_OFF` or `EMBEDDING_NOT_READY`"},
        503: {"description": "The search took too long and was stopped (`SEARCH_TIMED_OUT`)"},
    },
)
def find_similar(
    request: Request,
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
    master_id: Annotated[UUID, Query(description="The question to start from.")],
    limit: Annotated[int, Query(ge=1, le=similar.MOST)] = similar.DEFAULT,
) -> SimilarOut:
    timeout_ms: int = request.app.state.settings.search_timeout_ms
    with database.transaction(principal.tenant_context) as session:
        found = similar.find_similar(
            session, principal, master_id=master_id, limit=limit, timeout_ms=timeout_ms
        )
        items = _items(session, principal, [n.row for n in found.neighbours])
        data = [
            SimilarQuestion(
                question=item,
                closeness=n.closeness,
                exact_duplicate=n.exact_duplicate,
                distance=format(n.distance, "f") if found.show_distance else None,
            )
            for n, item in zip(found.neighbours, items, strict=True)
        ]
    return SimilarOut(data=data, other_model=found.other_model)


@router.get(
    "/questions/by-code/{code}",
    summary="One question of the bank, found by its code (F-02)",
    description="Typed codes are forgiven: lower case, spaces and dashes are fine, and `O`, `I`"
    " and `L` read as `0`, `1` and `1`. Another coaching's code, a code that does not exist and"
    " a private draft that is not yours all answer 404.",
    responses={**_DENIED, **_NOT_FOUND, 422: {"description": "Not a code (`INVALID_CODE`)"}},
)
def get_by_code(
    code: Annotated[str, Path(max_length=40)],
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
) -> BankItem:
    with database.transaction(principal.tenant_context) as session:
        row = service.find_by_code(session, principal, code)
        return _items(session, principal, [row])[0]


def _weight(weight: trends.Weight) -> TrendWeight:
    return TrendWeight(
        id=weight.id,
        name=weight.name,
        counts=[TrendCount(year=y, questions=n) for y, n in sorted(weight.counts.items())],
    )


@router.get(
    "/trends",
    summary="Past papers: chapter and concept weight per year (Q-04)",
    description="Counts the published past-year questions of one exam in this coaching's bank,"
    " by year, chapter and main concept. One language is counted at a time, so a translation is"
    " not counted twice. It reflects only the past papers the bank holds.",
    responses=_DENIED,
)
def past_paper_trends(
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
    exam_id: UUID,
    subject_id: UUID | None = None,
    language: Annotated[
        str | None, Query(pattern=r"^[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*$", max_length=20)
    ] = None,
) -> TrendsOut:
    with database.transaction(
        principal.tenant_context, isolation_level="REPEATABLE READ"
    ) as session:
        found = trends.past_paper_trends(
            session, principal, exam_id, subject_id=subject_id, language=language
        )
    return TrendsOut(
        years=[TrendYear(year=year, questions=found.totals[year]) for year in found.years],
        chapters=[_weight(w) for w in found.chapters],
        concepts=[_weight(w) for w in found.concepts],
        language=found.language,
        languages=found.languages,
    )


@router.get(
    "/coverage",
    summary="Where the bank is thin: published questions by concept, difficulty and format (Q-02)",
    description="One subject, by main concept, one language at a time.",
    responses={**_DENIED, 404: {"description": "No such subject"}},
)
def coverage_map(
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
    subject_id: UUID,
    language: Annotated[
        str | None, Query(pattern=r"^[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*$", max_length=20)
    ] = None,
) -> CoverageOut:
    with database.transaction(
        principal.tenant_context, isolation_level="REPEATABLE READ"
    ) as session:
        found = coverage.coverage(session, principal, subject_id, language=language)
    return CoverageOut(
        concepts=[CoverageConcept(id=i, name=name) for i, name in found.concepts],
        cells=[
            CoverageCell(
                concept_id=c.concept_id,
                difficulty=c.difficulty,
                question_type=c.question_type,
                questions=c.questions,
            )
            for c in found.cells
        ],
        language=found.language,
        languages=found.languages,
    )


@router.get(
    "/concept-counts",
    summary="How many questions carry each concept of a subject (C-07)",
    description="Counts only questions you may see, the same ones the bank lists for the filter"
    " `concept_id`: a concept merged into another is counted under that one. Archived questions"
    " are not counted. One call per subject, so a screen does not ask once per concept.",
    responses=_DENIED,
)
def concept_counts(
    subject_id: UUID,
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
) -> ConceptCounts:
    with database.transaction(principal.tenant_context) as session:
        found = service.concept_counts(session, principal, subject_id)
    ordered = sorted(found.items(), key=lambda item: (-item[1], str(item[0])))
    return ConceptCounts(
        subject_id=subject_id,
        data=[ConceptCount(concept_id=concept, questions=n) for concept, n in ordered],
    )


@router.get(
    "/flags",
    summary="The flags in the live bank, with how many questions carry each (M14 14j, L-02)",
    description="Admins and the Owner only. Counts the questions you see in the live bank; the"
    " most used flag first. Filter the bank by one with `flag=name`.",
    responses=_DENIED,
)
def list_bank_flags(
    principal: CurrentPrincipal,
    database: Annotated[Database, Depends(get_database)],
) -> BankFlags:
    with database.transaction(principal.tenant_context) as session:
        rows = service.bank_flags(session, principal)
    return BankFlags(data=[BankFlagCount(name=n, questions=q, blocking=b) for n, q, b in rows])
