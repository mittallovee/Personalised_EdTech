"""M15 15a (J-01, design note §2, M15-D2 to D5). Draw a paper from a pattern.

A paper has groups (a subject, for one or both classes) and pattern rows (a question type, how
many per group, and its marks). Each group's total is shared over its chapters, each row over the
difficulty bands, and every place is filled with a published question that prints, one per family,
in a seeded order: the same recipe and seed give the same paper.

A short bank is never filled quietly (M15-D4). What cannot be filled is reported by chapter, type
and band; only when the recipe allows it does a place borrow from another chosen chapter or from a
nearby band, and the pick then says so.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from enum import StrEnum
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from qbank.core.auth import Principal
from qbank.core.errors import ValidationFailed
from qbank.core.permissions import Action, require
from qbank.modules.questions.public import masters_from_sources, printable, published_refs
from qbank.modules.quicktests.blueprint import (
    BAND_RANGE,
    NEAR,
    Band,
    Place,
    places,
    split_chapters,
)
from qbank.modules.quicktests.models import QuickTestItem
from qbank.modules.search.public import (
    ChapterDrawn,
    ChapterDrawSpec,
    chapter_counts,
    draw_by_chapter,
)
from qbank.modules.taxonomy.public import syllabus_of

MOST_QUESTIONS = 200


@dataclass(frozen=True, slots=True)
class Row:
    question_type: str
    count: int  # per group
    marks_correct: int
    marks_wrong: int


@dataclass(frozen=True, slots=True)
class Group:
    subject_ids: tuple[UUID, ...]
    chapter_ids: tuple[UUID, ...] = ()  # none: the full syllabus of the subjects
    fixed: dict[UUID, int] = field(default_factory=dict)  # numbers typed for some chapters


@dataclass(frozen=True, slots=True)
class Recipe:
    rows: tuple[Row, ...]
    groups: tuple[Group, ...]
    seed: int
    mix: tuple[int, int, int] | None = None  # percent easy, middle, hard; none: any difficulty
    sources: tuple[str, ...] = ()  # none: any source
    leave_out_used: bool = True  # leave out questions of this coaching's saved papers (M15-D5)
    other_chapters: bool = False  # a short place may take from another chosen chapter
    near_difficulty: bool = False  # a short place may take from a nearby band
    language: str | None = None


class Borrowed(StrEnum):
    OTHER_CHAPTER = "OTHER_CHAPTER"
    NEAR_DIFFICULTY = "NEAR_DIFFICULTY"


@dataclass(frozen=True, slots=True)
class PaperPick:
    group: int
    row: int
    master_id: UUID
    version_id: UUID
    revision_id: UUID
    code: str
    question_type: str
    chapter_id: UUID
    difficulty: int | None
    band: Band  # the band the place asked for
    marks_correct: int
    marks_wrong: int
    borrowed: Borrowed | None = None
    wanted_chapter_id: UUID | None = None  # when borrowed from another chapter


@dataclass(frozen=True, slots=True)
class Shortage:
    group: int
    row: int
    chapter_id: UUID
    band: Band
    short: int


@dataclass(frozen=True, slots=True)
class ChapterShare:
    group: int
    chapter_id: UUID
    share: int
    in_bank: int


@dataclass(slots=True)
class PaperDraw:
    picks: list[PaperPick] = field(default_factory=list)
    shortages: list[Shortage] = field(default_factory=list)
    shares: list[ChapterShare] = field(default_factory=list)


def _bad(message: str) -> ValidationFailed:
    return ValidationFailed(message, code="TEST_PATTERN_INVALID")


def _chapters(session: Session, group: Group) -> list[UUID]:
    """The group's chapters in syllabus order: the chosen ones, or all of them."""
    every: list[UUID] = []
    for subject_id in group.subject_ids:
        syllabus = syllabus_of(session, subject_id)
        if syllabus is None:
            raise _bad("A chosen subject is not in this coaching's syllabus.")
        every += [c.id for c in syllabus.chapters]
    if not group.chapter_ids:
        return every
    if any(c not in every for c in group.chapter_ids):
        raise _bad("A chosen chapter is not under the chosen subjects.")
    return [c for c in every if c in group.chapter_ids]


def _used(session: Session) -> tuple[UUID, ...]:
    """Questions already in this coaching's saved papers (the table is the coaching's own)."""
    return tuple(session.scalars(select(QuickTestItem.master_id).distinct()))


class _Pool:
    """Candidates per type and band, fetched once per group, then used up in order."""

    def __init__(
        self,
        fetch: Callable[[str, Band], dict[UUID, list[ChapterDrawn]]],
        usable: Callable[[UUID], tuple[UUID, UUID] | None],
    ) -> None:
        self._fetch = fetch
        self._usable = usable
        self._lists: dict[tuple[str, Band], dict[UUID, list[ChapterDrawn]]] = {}
        self.families: set[UUID] = set()

    def take(
        self, question_type: str, band: Band, chapter: UUID
    ) -> tuple[ChapterDrawn, UUID, UUID] | None:
        key = (question_type, band)
        if key not in self._lists:
            self._lists[key] = self._fetch(question_type, band)
        waiting = self._lists[key].get(chapter, [])
        while waiting:
            found = waiting.pop(0)
            if found.family_id in self.families:
                continue
            ref = self._usable(found.master_id)
            if ref is None:
                continue
            self.families.add(found.family_id)
            return found, ref[0], ref[1]
        return None

    def richest(self, question_type: str, band: Band, chapters: list[UUID]) -> list[UUID]:
        """Chapters with candidates left, most first (then syllabus order)."""
        key = (question_type, band)
        if key not in self._lists:
            self._lists[key] = self._fetch(question_type, band)
        lists = self._lists[key]
        return sorted(
            (c for c in chapters if lists.get(c)), key=lambda c: (-len(lists[c]), chapters.index(c))
        )


def draw_paper(session: Session, principal: Principal, recipe: Recipe) -> PaperDraw:
    require(principal, Action.CREATE_QUESTIONS)
    if not recipe.rows or not recipe.groups:
        raise _bad("A paper needs at least one question type and one subject.")
    if any(r.count < 0 for r in recipe.rows) or sum(r.count for r in recipe.rows) == 0:
        raise _bad("A paper needs at least one question.")
    if sum(r.count for r in recipe.rows) * len(recipe.groups) > MOST_QUESTIONS:
        raise ValidationFailed("Too many questions for one test.", code="TEST_TOO_LARGE")
    only = (
        masters_from_sources(session, principal, list(recipe.sources)) if recipe.sources else None
    )
    leave_out = _used(session) if recipe.leave_out_used else ()
    types = tuple(dict.fromkeys(r.question_type for r in recipe.rows))
    result = PaperDraw()
    checked: dict[UUID, tuple[UUID, UUID] | None] = {}

    def usable(master_id: UUID) -> tuple[UUID, UUID] | None:
        if master_id not in checked:
            ref = published_refs(session, principal, [master_id]).get(master_id)
            ok = ref is not None and ref.revision_id in printable(
                session, principal, [ref.revision_id]
            )
            checked[master_id] = (ref.version_id, ref.revision_id) if ok and ref else None
        return checked[master_id]

    families: set[UUID] = set()
    for g, group in enumerate(recipe.groups):
        chapters = _chapters(session, group)
        if not chapters:
            raise _bad("A chosen subject has no chapters yet.")
        in_bank = chapter_counts(
            session, principal, chapter_ids=tuple(chapters), question_types=types, only=only
        )
        total = sum(r.count for r in recipe.rows)
        try:
            share = split_chapters(total, chapters, in_bank, group.fixed)
        except ValueError as error:
            raise _bad(str(error)) from None
        result.shares += [ChapterShare(g, c, share[c], in_bank.get(c, 0)) for c in chapters]

        fetch = _fetcher(session, principal, recipe, chapters, total, leave_out, only)
        pool = _Pool(fetch, usable)
        pool.families = families
        group_places = places([r.count for r in recipe.rows], share, recipe.mix, recipe.seed)
        _fill(result, pool, recipe, g, chapters, group_places)
    result.picks.sort(key=lambda p: (p.group, p.row))
    return result


def _fetcher(
    session: Session,
    principal: Principal,
    recipe: Recipe,
    chapters: list[UUID],
    total: int,
    leave_out: tuple[UUID, ...],
    only: tuple[UUID, ...] | None,
) -> Callable[[str, Band], dict[UUID, list[ChapterDrawn]]]:
    def fetch(question_type: str, band: Band) -> dict[UUID, list[ChapterDrawn]]:
        low, high = BAND_RANGE[band]
        return draw_by_chapter(
            session,
            principal,
            ChapterDrawSpec(
                question_type=question_type,
                chapter_ids=tuple(chapters),
                per_chapter=total + 5,  # enough for every place of the group, and some spare
                seed=recipe.seed,
                difficulty_min=low,
                difficulty_max=high,
                language=recipe.language,
                leave_out=leave_out,
                only=only,
            ),
        )

    return fetch


def _fill(
    result: PaperDraw,
    pool: _Pool,
    recipe: Recipe,
    g: int,
    chapters: list[UUID],
    group_places: list[Place],
) -> None:
    def pick(
        place: Place,
        found: tuple[ChapterDrawn, UUID, UUID],
        borrowed: Borrowed | None = None,
        wanted_chapter_id: UUID | None = None,
    ) -> None:
        drawn, version_id, revision_id = found
        row = recipe.rows[place.row]
        result.picks.append(
            PaperPick(
                group=g,
                row=place.row,
                master_id=drawn.master_id,
                version_id=version_id,
                revision_id=revision_id,
                code=drawn.code,
                question_type=row.question_type,
                chapter_id=drawn.chapter_id,
                difficulty=drawn.difficulty,
                band=place.band,
                marks_correct=row.marks_correct,
                marks_wrong=row.marks_wrong,
                borrowed=borrowed,
                wanted_chapter_id=wanted_chapter_id,
            )
        )

    left: list[Place] = []
    for place in group_places:
        found = pool.take(recipe.rows[place.row].question_type, place.band, place.chapter_id)
        if found is None:
            left.append(place)
        else:
            pick(place, found)
    still: list[Place] = []
    for place in left:
        question_type = recipe.rows[place.row].question_type
        found = None
        if recipe.other_chapters:
            for chapter in pool.richest(question_type, place.band, chapters):
                if (found := pool.take(question_type, place.band, chapter)) is not None:
                    pick(place, found, Borrowed.OTHER_CHAPTER, place.chapter_id)
                    break
        if found is None and recipe.near_difficulty:
            for band in NEAR[place.band]:
                if (found := pool.take(question_type, band, place.chapter_id)) is not None:
                    pick(place, found, Borrowed.NEAR_DIFFICULTY)
                    break
        if found is None:
            still.append(place)
    short: dict[tuple[int, UUID, Band], int] = {}
    for place in still:
        key = (place.row, place.chapter_id, place.band)
        short[key] = short.get(key, 0) + 1
    result.shortages += [
        Shortage(g, row, chapter, band, n) for (row, chapter, band), n in short.items()
    ]
