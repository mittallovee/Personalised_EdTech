"""The free rule checks that run on every save and read (Q-03)."""

from typing import Any

import pytest

from qbank.modules.questions.findings import Level
from qbank.modules.questions.validate import validate_content


def text(value: str) -> list[dict[str, str]]:
    return [{"kind": "paragraph", "text": value}]


def scq(*options: str, answer: str = "A", solution: str | None = None) -> dict[str, Any]:
    content: dict[str, Any] = {
        "schema_version": 1,
        "question_type": "SCQ",
        "options": [{"id": "ABCD"[i], "content": text(value)} for i, value in enumerate(options)],
        "answer": {"option_id": answer},
    }
    if solution is not None:
        content["solution"] = text(solution)
    return content


def codes(content: dict[str, Any], level: Level) -> list[str]:
    ours = ("IDENTICAL", "SAME_VALUE", "NAMES_OTHER")
    return [
        f.code
        for f in validate_content(content)
        if f.level is level and any(part in f.code for part in ours)
    ]


def test_two_options_that_read_the_same_are_a_mistake() -> None:
    assert codes(scq("2 m/s", " 2  m/s ", "3 m/s", "4 m/s"), Level.ERROR) == ["OPTIONS_IDENTICAL"]


def test_letter_case_makes_options_different() -> None:
    assert codes(scq("5 mW", "5 MW", "6 mW", "7 mW"), Level.ERROR) == []


def test_equations_differing_only_in_spacing_are_the_same() -> None:
    content = scq("a", "b", "c", "d")
    for i, source in enumerate(["x^2 + 1", "x^2+1"]):
        content["options"][i]["content"] = [
            {"kind": "equation", "format": "latex", "source": source}
        ]
    assert codes(content, Level.ERROR) == ["OPTIONS_IDENTICAL"]


def test_blank_options_are_not_called_identical() -> None:
    assert codes(scq("", "", "c", "d"), Level.ERROR) == []


def test_the_same_number_written_two_ways_is_a_warning() -> None:
    assert codes(scq("0.5", "0.50", "1", "2"), Level.WARNING) == ["OPTIONS_SAME_VALUE"]


def test_two_matching_options_with_one_mapping_are_a_mistake() -> None:
    content = {
        "schema_version": 1,
        "question_type": "MATCHING",
        "options": [
            {"id": "A", "mapping": {"P": ["1", "2"]}},
            {"id": "B", "mapping": {"P": ["2", "1"]}},
        ],
    }
    assert codes(content, Level.ERROR) == ["MAPPING_IDENTICAL"]


@pytest.mark.parametrize(
    ("solution", "warned"),
    [
        ("So the correct option is (B).", True),
        ("Answer: C", True),
        ("So the answer is A.", False),
        ("The answer is a large number.", False),
        ("At first the answer is B, but in fact the answer is A.", False),
        (None, False),
    ],
)
def test_a_solution_naming_another_option_is_pointed_out(
    solution: str | None, warned: bool
) -> None:
    found = codes(scq("1", "2", "3", "4", answer="A", solution=solution), Level.WARNING)
    assert found == (["SOLUTION_NAMES_OTHER_OPTION"] if warned else [])


@pytest.mark.parametrize("content", [{"options": "no"}, {"options": [1, None]}, {"left": {}}])
def test_bad_shapes_never_raise(content: dict[str, Any]) -> None:
    validate_content({"schema_version": 1, "question_type": "SCQ", **content})
