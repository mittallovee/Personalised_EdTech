"""M15 15a (J-01, design note §2 and M15-D2, D3). How many questions go where, before any is drawn.

Pure arithmetic, no database: a subject's total is shared over its chapters, each pattern row's
count over the difficulty bands, and then every question place gets a chapter so that every
chapter gets its share and every row its count. The same seed always gives the same places.
"""

import hashlib
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID


class Band(StrEnum):
    """Difficulty bands on the 1-10 scale (M15-D3)."""

    EASY = "EASY"
    MIDDLE = "MIDDLE"
    HARD = "HARD"
    ANY = "ANY"  # no difficulty asked for


BAND_RANGE: dict[Band, tuple[int | None, int | None]] = {
    Band.EASY: (1, 3),
    Band.MIDDLE: (4, 6),
    Band.HARD: (7, 10),
    Band.ANY: (None, None),
}

# The paper levels of the screen: percent easy, middle, hard (M15-D3). Editable on the screen.
LEVELS: dict[str, tuple[int, int, int]] = {
    "EASY": (60, 30, 10),
    "MEDIUM": (30, 50, 20),
    "HARD": (10, 40, 50),
}

# When a band runs short and a nearby difficulty is allowed, these are tried, in order.
NEAR: dict[Band, tuple[Band, ...]] = {
    Band.EASY: (Band.MIDDLE,),
    Band.MIDDLE: (Band.EASY, Band.HARD),
    Band.HARD: (Band.MIDDLE,),
    Band.ANY: (),
}


@dataclass(frozen=True, slots=True)
class Place:
    """One question place on the paper: which row (by index), which chapter, which band."""

    row: int
    chapter_id: UUID
    band: Band


def _order(seed: int, *parts: object) -> str:
    return hashlib.sha256(":".join(str(p) for p in (seed, *parts)).encode()).hexdigest()


def largest_remainder(total: int, weights: Sequence[int]) -> list[int]:
    """``total`` shared in proportion to ``weights``; the leftovers go to the largest remainders,
    earlier ones first on a tie. Weights of zero get nothing unless every weight is zero."""
    if total < 0 or any(w < 0 for w in weights):
        raise ValueError("Negative numbers cannot be shared.")
    if not weights:
        return []
    if sum(weights) == 0:
        weights = [1] * len(weights)
    whole = sum(weights)
    shares = [total * w // whole for w in weights]
    order = sorted(range(len(weights)), key=lambda i: (-(total * weights[i] % whole), i))
    for i in order[: total - sum(shares)]:
        shares[i] += 1
    return shares


def split_chapters(
    total: int,
    chapters: Sequence[UUID],
    in_bank: Mapping[UUID, int],
    fixed: Mapping[UUID, int] | None = None,
) -> dict[UUID, int]:
    """A subject's ``total`` over its ``chapters`` (M15-D2). Typed numbers (``fixed``) stay; the
    rest is split equally over the other chapters, and what does not divide goes one each to the
    chapters with the most questions in the bank (then the earlier chapter)."""
    fixed = dict(fixed or {})
    if any(c not in chapters for c in fixed):
        raise ValueError("A chapter's number was given for a chapter that is not chosen.")
    if any(n < 0 for n in fixed.values()):
        raise ValueError("A chapter cannot have fewer than no questions.")
    rest = total - sum(fixed.values())
    if rest < 0:
        raise ValueError("The chapters' numbers add up to more than the subject's total.")
    free = [c for c in chapters if c not in fixed]
    if not free:
        if rest:
            raise ValueError("The chapters' numbers add up to less than the subject's total.")
        return {c: fixed[c] for c in chapters}
    each, spare = divmod(rest, len(free))
    richest = sorted(free, key=lambda c: (-in_bank.get(c, 0), chapters.index(c)))[:spare]
    shares = {c: each + (1 if c in richest else 0) for c in free}
    return {c: fixed.get(c, shares.get(c, 0)) for c in chapters}


def band_counts(count: int, mix: tuple[int, int, int] | None) -> dict[Band, int]:
    """A row's ``count`` over easy, middle and hard (percent), or all ANY with no mix."""
    if mix is None:
        return {Band.ANY: count}
    if len(mix) != 3 or sum(mix) != 100 or min(mix) < 0:
        raise ValueError("The difficulty mix must be three percentages that add up to 100.")
    easy, middle, hard = largest_remainder(count, list(mix))
    return {Band.EASY: easy, Band.MIDDLE: middle, Band.HARD: hard}


def places(
    rows: Sequence[int],
    quota: Mapping[UUID, int],
    mix: tuple[int, int, int] | None,
    seed: int,
) -> list[Place]:
    """Every place of one subject. ``rows`` is each pattern row's count; the result has exactly
    that many places per row (with the row's band counts) and exactly ``quota`` per chapter.

    Places are handed out one at a time to the chapter that has used the smallest part of its
    share so far, so each chapter gets a fair spread of rows and bands rather than a block."""
    if sum(rows) != sum(quota.values()):
        raise ValueError("The rows and the chapters do not count the same number of questions.")
    wanted: list[tuple[int, Band]] = []
    for index, count in enumerate(rows):
        for band, n in band_counts(count, mix).items():
            wanted += [(index, band)] * n
    left = {c: n for c, n in quota.items() if n > 0}
    given = dict.fromkeys(left, 0)
    out: list[Place] = []
    for number, (row, band) in enumerate(wanted):
        chapter = min(
            left,
            key=lambda c: (given[c] / quota[c], _order(seed, "place", number, c)),
        )
        out.append(Place(row, chapter, band))
        given[chapter] += 1
        left[chapter] -= 1
        if left[chapter] == 0:
            del left[chapter]
    return out


type Key = tuple[str, Band]  # what a place asks for: a question type in a band


def fit_to_bank(
    laid: Sequence[Place],
    types: Sequence[str],
    available: Callable[[str, Band, UUID], int],
) -> list[Place]:
    """``laid`` with chapters traded between places so that the bank can fill as many as possible.

    ``places`` does not know what each chapter holds, so it can ask a chapter for a type or band
    it has none of, while another chapter has both kinds. ``types`` is each row's question type and
    ``available`` says how many questions a chapter offers of a type in a band. Every place keeps
    its row and band and every chapter its number of places; a layout the bank can already fill
    comes back unchanged."""
    keys: list[Key] = [(types[p.row], p.band) for p in laid]
    quota = Counter(p.chapter_id for p in laid)
    room = {(key, c): available(*key, c) for key in dict.fromkeys(keys) for c in quota}
    asked = Counter(zip(keys, (p.chapter_id for p in laid), strict=True))
    # How many places of each key each chapter fills: first as laid, cut to what it has.
    filled = Counter({at: min(n, room[at]) for at, n in asked.items()})
    used: Counter[UUID] = Counter()
    for (_, chapter), n in filled.items():
        used[chapter] += n
    for key, wanted in Counter(keys).items():
        for _ in range(wanted - sum(filled[key, c] for c in quota)):
            if not _fill_one_more(key, filled, used, quota, room):
                break
    return _relaid(laid, keys, filled, quota)


def _fill_one_more(
    start: Key,
    filled: Counter[tuple[Key, UUID]],
    used: Counter[UUID],
    quota: Mapping[UUID, int],
    room: Mapping[tuple[Key, UUID], int],
) -> bool:
    """Fill one more place asking for ``start``, moving other places to other chapters when that
    is what makes room (an augmenting path of the maximum-flow method). False when none can."""
    came: dict[UUID, tuple[Key, UUID | None]] = {}  # chapter: (who moves in, from where)
    waiting: list[tuple[Key, UUID | None]] = [(start, None)]
    for key, leaving in waiting:  # grows as it is read: a breadth-first search
        for chapter in quota:
            if chapter in came or filled[key, chapter] >= room[key, chapter]:
                continue
            came[chapter] = (key, leaving)
            if used[chapter] < quota[chapter]:
                used[chapter] += 1
                at: UUID | None = chapter
                while at is not None:
                    mover, previous = came[at]
                    filled[mover, at] += 1
                    if previous is not None:
                        filled[mover, previous] -= 1
                    at = previous
                return True
            waiting += [(k, chapter) for (k, c), n in filled.items() if c == chapter and n > 0]
    return False


def _relaid(
    laid: Sequence[Place],
    keys: Sequence[Key],
    filled: Counter[tuple[Key, UUID]],
    quota: Mapping[UUID, int],
) -> list[Place]:
    """The places in their order with the chapters of ``filled``: each stays where it can, the
    rest move, and those nothing can fill take the chapters that still lack places."""
    left = Counter(filled)
    chosen: dict[int, UUID] = {}
    for i, (key, place) in enumerate(zip(keys, laid, strict=True)):
        if left[key, place.chapter_id]:
            left[key, place.chapter_id] -= 1
            chosen[i] = place.chapter_id
    for i, key in enumerate(keys):
        if i not in chosen and (chapter := next((c for c in quota if left[key, c]), None)):
            left[key, chapter] -= 1
            chosen[i] = chapter
    spare = Counter(quota) - Counter(chosen.values())
    for i, place in enumerate(laid):
        if i not in chosen:
            chosen[i] = place.chapter_id if spare[place.chapter_id] else next(iter(+spare))
            spare[chosen[i]] -= 1
    return [Place(p.row, chosen[i], p.band) for i, p in enumerate(laid)]
