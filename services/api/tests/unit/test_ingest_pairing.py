"""M9 9g (T76, part): matching the questions of a paper to the lines of its key. Pure rules."""

from uuid import UUID, uuid4

import pytest

from qbank.modules.ingestion.pairing import E, Q, key_agrees, match, norm_number, norm_section


def q(number: str | None, *, section: str | None = None, answer: dict[str, object] | None = None,
      kind: str = "SCQ") -> Q:  # fmt: skip
    return Q(uuid4(), number, section, kind, answer)


def e(number: str, answer: str | None = "B", *, section: str | None = None,
      solution: str | None = None) -> E:  # fmt: skip
    return E(uuid4(), number, section, answer, solution)


@pytest.mark.parametrize(
    ("printed", "expected"),
    [
        ("12", "12"),
        ("Q.12", "12"),
        ("q12", "12"),
        ("12.", "12"),
        ("(12)", "12"),
        ("Question 12", "12"),
        ("Ques. 12:", "12"),
        ("12(a)", "12a"),
        ("12 A", "12a"),
        ("  ", None),
        (None, None),
    ],
)
def test_a_printed_number_is_reduced_to_a_key(printed: str | None, expected: str | None) -> None:
    assert norm_number(printed) == expected


def test_sections_are_compared_without_style() -> None:
    assert norm_section("Physics,  Section A") == norm_section("physics section a")
    assert norm_section(" ") is None and norm_section(None) is None


def verdict(
    questions: list[Q], entries: list[E], which: int = 0
) -> tuple[str, UUID | None, str | None]:
    result = match(questions, entries)[questions[which].id]
    return result.pairing, result.entry_id, result.note


def test_one_line_with_the_same_number_is_a_match() -> None:
    line = e("12")
    assert verdict([q("Q.12")], [line, e("13")]) == ("MATCHED", line.id, None)


def test_no_line_for_the_number_is_none_with_a_reason() -> None:
    pairing, entry, note = verdict([q("5")], [e("6")])
    assert (pairing, entry) == ("NONE", None) and "no line for number 5" in (note or "")


def test_a_question_with_no_printed_number_cannot_be_matched() -> None:
    pairing, _, note = verdict([q(None)], [e("1")])
    assert pairing == "NONE" and "no number" in (note or "")


def test_a_number_printed_twice_is_ambiguous_for_both_questions() -> None:
    first, second = q("5"), q("5")
    result = match([first, second, q("6")], [e("5"), e("6")])
    assert result[first.id].pairing == result[second.id].pairing == "AMBIGUOUS"
    assert result[first.id].entry_id is None  # not guessed
    assert "more than once" in (result[first.id].note or "")


def test_the_same_number_in_two_sections_is_told_apart_by_the_section() -> None:
    physics, chemistry = q("1", section="Physics"), q("1", section="Chemistry")
    p_line, c_line = e("1", "A", section="Physics"), e("1", "D", section="Chemistry")
    result = match([physics, chemistry], [c_line, p_line])
    assert result[physics.id].entry_id == p_line.id and result[physics.id].pairing == "MATCHED"
    assert result[chemistry.id].entry_id == c_line.id


def test_a_key_without_sections_still_serves_questions_with_sections() -> None:
    line = e("3")
    assert verdict([q("3", section="Physics")], [line])[0:2] == ("MATCHED", line.id)


def test_two_lines_that_agree_are_one_line_and_two_that_do_not_are_ambiguous() -> None:
    same = [e("4", "B"), e("4", " b ")]
    assert verdict([q("4")], same)[0] == "MATCHED"
    pairing, entry, note = verdict([q("4")], [e("4", "B"), e("4", "C")])
    assert (pairing, entry) == ("AMBIGUOUS", None)  # no line is picked
    assert "do not agree" in (note or "")


def test_a_key_that_disagrees_with_the_page_is_a_conflict_and_says_both() -> None:
    pairing, _, note = verdict([q("1", answer={"option_id": "B"})], [e("1", "C")])
    assert pairing == "CONFLICT"
    assert note == "The page prints B, the key says C."


def test_a_key_that_agrees_with_the_page_is_a_match() -> None:
    assert verdict([q("1", answer={"option_id": "B"})], [e("1", "(b)")])[0] == "MATCHED"


def test_a_key_that_numbers_the_options_is_read_as_letters() -> None:
    page_says_b = q("1", answer={"option_id": "B"})
    assert verdict([page_says_b], [e("1", "2")])[0] == "MATCHED"  # option 2 is B
    assert verdict([page_says_b], [e("1", "3")])[0] == "CONFLICT"  # option 3 is C


def test_numbers_compare_as_numbers_not_text() -> None:
    page = q("7", answer={"value": 42}, kind="INTEGER")
    assert key_agrees(page, e("7", "42")) is True
    assert key_agrees(page, e("7", "43")) is False
    exact = q("8", answer={"mode": "exact", "value": "9.81"}, kind="NUMERICAL")
    assert key_agrees(exact, e("8", "9.81")) is True
    assert key_agrees(exact, e("8", "9.80")) is False


def test_an_answer_that_cannot_be_compared_is_not_a_conflict() -> None:
    assert key_agrees(q("1"), e("1", "B")) is None  # the page printed no answer
    assert key_agrees(q("1", answer={"option_id": "B"}), e("1", None)) is None  # the key has none
    assert key_agrees(q("1", answer={"option_id": "B"}), e("1", "see solution")) is None
    assert verdict([q("1", answer={"option_id": "B"})], [e("1", "see solution")])[0] == "MATCHED"


def test_a_multi_correct_key_compares_as_a_set_of_letters() -> None:
    page = q("2", answer={"option_ids": ["A", "C"]}, kind="MULTI_CORRECT")
    assert key_agrees(page, e("2", "A, C")) is True
    assert key_agrees(page, e("2", "1,3")) is True  # numbered options
    assert key_agrees(page, e("2", "A, B")) is False


def test_every_question_gets_a_verdict_and_none_is_lost() -> None:
    questions = [q(str(n)) for n in range(1, 6)]
    entries = [e("1"), e("2"), e("9")]
    result = match(questions, entries)
    assert set(result) == {x.id for x in questions}
    assert [result[x.id].pairing for x in questions] == [
        "MATCHED",
        "MATCHED",
        "NONE",
        "NONE",
        "NONE",
    ]
