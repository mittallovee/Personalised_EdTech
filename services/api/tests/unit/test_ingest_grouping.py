"""M9 9f (T77, part): which files belong together and what each one is. Pure rules."""

import pytest

from qbank.modules.ingestion.grouping import best_title, role_of, title_key


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("JEE Main 2024 Shift 1", "jee main 2024 shift 1"),
        ("JEE Main 2024 Shift 1 - Answer Key", "jee main 2024 shift 1"),
        ("  JEE  MAIN, 2024: Shift-1 (Solutions) ", "jee main 2024 shift 1"),
        ("Mock Test 7 Paper", "mock test 7"),
        ("Électricité Test 3", "electricite test 3"),
        ("Answer Key", None),  # only words that say what kind of file it is
        ("", None),
        (None, None),
    ],
)
def test_the_key_of_a_title_ignores_the_kind_of_file_and_the_style(
    title: str | None, expected: str | None
) -> None:
    assert title_key(title) == expected


def test_the_same_paper_with_a_different_number_is_a_different_paper() -> None:
    assert title_key("JEE Main 2024 Paper 1") != title_key("JEE Main 2024 Paper 2")
    assert title_key("Mock Test 7") != title_key("Mock Test 8")


def test_numbers_alone_never_make_a_key() -> None:
    assert title_key(None) is None  # no title: the question numbers say nothing about the paper


def test_the_best_title_is_the_one_most_pages_agree_on() -> None:
    titles = ["Mock Test 7", None, "mock test 7 - key", "Mock Test 8", "MOCK TEST 7"]
    assert best_title(titles) == "Mock Test 7"  # the first spelling of the winning title
    assert best_title([None, "", "Answer Key"]) is None
    assert best_title([]) is None


def test_a_tie_goes_to_the_earliest_page() -> None:
    assert best_title(["Alpha", "Beta"]) == "Alpha"


@pytest.mark.parametrize(
    ("kinds", "role"),
    [
        (["QUESTIONS", "QUESTIONS", "OTHER"], "PAPER"),
        (["ANSWER_KEY", "ANSWER_KEY"], "KEY"),
        (["SOLUTIONS"], "SOLUTIONS"),
        (["QUESTIONS", "ANSWER_KEY"], "MIXED"),
        (["ANSWER_KEY", "SOLUTIONS"], "MIXED"),
        (["MIXED"], "MIXED"),
        (["OTHER", None], "OTHER"),
        ([], "OTHER"),
    ],
)
def test_a_file_is_what_its_pages_are(kinds: list[str | None], role: str) -> None:
    assert role_of(kinds)[0] == role


def test_the_evidence_says_what_the_pages_were() -> None:
    role, evidence = role_of(["QUESTIONS", "QUESTIONS", "ANSWER_KEY"])
    assert role == "MIXED"
    assert evidence == "2 pages of questions, 1 page of an answer key"
    assert "no page could be read" in role_of([None])[1]
