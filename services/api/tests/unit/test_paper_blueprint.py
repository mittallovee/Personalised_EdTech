"""M15 15a (design note M15-D2, D3): how many questions go where. Pure: no database."""

from collections import Counter
from collections.abc import Callable
from itertools import permutations
from uuid import UUID, uuid4

import pytest
from hypothesis import given
from hypothesis import strategies as st

from qbank.modules.quicktests.blueprint import (
    LEVELS,
    Band,
    Place,
    band_counts,
    fit_to_bank,
    largest_remainder,
    places,
    split_chapters,
)

A, B, C, D = (uuid4() for _ in range(4))


def test_a_total_that_divides_is_shared_equally() -> None:
    assert split_chapters(12, [A, B, C], {}) == {A: 4, B: 4, C: 4}


def test_what_does_not_divide_goes_to_the_chapters_with_most_in_the_bank() -> None:
    # 10 over 3 chapters: 3 each and 1 spare, to C, which has the most questions.
    assert split_chapters(10, [A, B, C], {A: 5, B: 9, C: 40}) == {A: 3, B: 3, C: 4}
    # On a tie in the bank, the earlier chapter gets it.
    assert split_chapters(11, [A, B, C], {A: 9, B: 9, C: 1}) == {A: 4, B: 4, C: 3}


def test_typed_numbers_stay_and_the_others_share_the_rest() -> None:
    assert split_chapters(20, [A, B, C, D], {}, {A: 8}) == {A: 8, B: 4, C: 4, D: 4}
    assert split_chapters(5, [A, B], {}, {A: 5}) == {A: 5, B: 0}


@pytest.mark.parametrize(
    ("fixed", "total"),
    [({A: 9}, 5), ({A: 2, B: 2}, 5), ({D: 1}, 5), ({A: -1}, 5)],
)
def test_numbers_that_cannot_work_are_refused(fixed: dict[UUID, int], total: int) -> None:
    with pytest.raises(ValueError, match=r"."):
        split_chapters(total, [A, B], {}, fixed)


def test_a_rows_count_follows_the_difficulty_mix() -> None:
    assert band_counts(10, LEVELS["EASY"]) == {Band.EASY: 6, Band.MIDDLE: 3, Band.HARD: 1}
    # 7.5, 12.5 and 5: the half goes to the earlier band.
    assert band_counts(25, LEVELS["MEDIUM"]) == {Band.EASY: 8, Band.MIDDLE: 12, Band.HARD: 5}
    assert band_counts(4, None) == {Band.ANY: 4}
    with pytest.raises(ValueError, match="100"):
        band_counts(4, (50, 30, 30))


@given(
    total=st.integers(min_value=0, max_value=500),
    weights=st.lists(st.integers(min_value=0, max_value=100), min_size=1, max_size=8),
)
def test_shares_always_add_up(total: int, weights: list[int]) -> None:
    shares = largest_remainder(total, weights)
    assert sum(shares) == total and len(shares) == len(weights)


def test_every_row_and_every_chapter_get_exactly_their_numbers() -> None:
    rows = [20, 5]  # JEE Main: 20 single, 5 integer, per subject
    quota = split_chapters(25, [A, B, C], {A: 1, B: 2, C: 3})
    laid = places(rows, quota, LEVELS["MEDIUM"], seed=7)
    assert Counter(p.row for p in laid) == {0: 20, 1: 5}
    assert Counter(p.chapter_id for p in laid) == quota
    bands = Counter((p.row, p.band) for p in laid)
    assert bands[(0, Band.EASY)] == 6 and bands[(0, Band.MIDDLE)] == 10
    assert bands[(0, Band.HARD)] == 4


def test_the_same_seed_lays_out_the_same_places() -> None:
    quota = {A: 4, B: 4, C: 4}
    first = places([8, 4], quota, LEVELS["EASY"], seed=11)
    assert places([8, 4], quota, LEVELS["EASY"], seed=11) == first


def test_each_chapter_gets_a_spread_of_rows_not_a_block() -> None:
    laid = places([6, 6], {A: 6, B: 6}, None, seed=3)
    for chapter in (A, B):
        assert Counter(p.row for p in laid if p.chapter_id == chapter) == {0: 3, 1: 3}


def test_rows_and_chapters_that_disagree_are_refused() -> None:
    with pytest.raises(ValueError, match="same number"):
        places([5], {A: 4}, None, seed=1)


def _shelf(stock: dict[tuple[str, UUID], int]) -> Callable[[str, Band, UUID], int]:
    return lambda question_type, _band, chapter: stock.get((question_type, chapter), 0)


def _filled(laid: list[Place], types: list[str], stock: dict[tuple[str, UUID], int]) -> int:
    asked = Counter((types[p.row], p.chapter_id) for p in laid)
    return sum(min(n, stock.get(at, 0)) for at, n in asked.items())


def test_chapters_trade_places_so_that_each_is_asked_for_what_it_has() -> None:
    # A has only single-correct questions and B only integer ones.
    types = ["SCQ", "INTEGER"]
    stock = {("SCQ", A): 2, ("INTEGER", B): 2}
    laid = [Place(0, A, Band.ANY), Place(0, B, Band.ANY), Place(1, A, Band.ANY)]
    laid.append(Place(1, B, Band.ANY))
    fitted = fit_to_bank(laid, types, _shelf(stock))
    assert [(p.row, p.chapter_id) for p in fitted] == [(0, A), (0, A), (1, B), (1, B)]


def test_a_layout_the_bank_can_fill_is_left_alone() -> None:
    quota = {A: 4, B: 4, C: 4}
    laid = places([8, 4], quota, LEVELS["EASY"], seed=11)
    assert fit_to_bank(laid, ["SCQ", "INTEGER"], lambda *_: 100) == laid


def test_what_nothing_can_fill_stays_counted_against_its_chapter() -> None:
    laid = [Place(0, A, Band.ANY), Place(0, B, Band.ANY)]
    assert fit_to_bank(laid, ["SCQ"], _shelf({("SCQ", A): 5})) == laid


@given(
    stock=st.lists(st.integers(min_value=0, max_value=3), min_size=9, max_size=9),
    rows=st.lists(st.integers(min_value=0, max_value=3), min_size=3, max_size=3),
    seed=st.integers(min_value=0, max_value=50),
)
def test_as_many_places_are_filled_as_any_trade_could(
    stock: list[int], rows: list[int], seed: int
) -> None:
    types = ["SCQ", "INTEGER", "MATCHING"]
    rows = rows if sum(rows) <= 7 else [2, 2, 2]  # few enough to try every arrangement
    held = {(t, c): stock[i * 3 + j] for i, t in enumerate(types) for j, c in enumerate([A, B, C])}
    quota = split_chapters(sum(rows), [A, B, C], {})
    laid = places(rows, quota, None, seed)
    fitted = fit_to_bank(laid, types, _shelf(held))
    assert [(p.row, p.band) for p in fitted] == [(p.row, p.band) for p in laid]
    assert Counter(p.chapter_id for p in fitted) == Counter(p.chapter_id for p in laid)
    best = max(
        _filled([Place(p.row, c, p.band) for p, c in zip(laid, order, strict=True)], types, held)
        for order in set(permutations(p.chapter_id for p in laid))
    )
    assert _filled(fitted, types, held) == best
