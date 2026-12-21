"""L-05: structure of the bank version, including unfinished drafts."""

import pytest

from qbank.modules.questions.bank_structure import structure_facts
from qbank.modules.questions.bank_text import MAX_TEXT, bank_text
from tests.unit.test_question_content import ALL_KINDS, FIXTURES, ready


@pytest.mark.parametrize("kind", ALL_KINDS)
@pytest.mark.parametrize("stage", ["draft", "ready"])
def test_structure_of_every_format(kind: str, stage: str) -> None:
    content = FIXTURES[kind][stage]
    facts = structure_facts(content)

    def size(field: str) -> int | None:
        return len(content[field]) if isinstance(content.get(field), list) else None

    assert facts.option_count == size("options")
    assert facts.statement_count == size("statements")
    assert facts.list_rows == size("left")
    assert facts.list_cols == size("right")
    assert facts.char_count == len(bank_text(content).stem_text)


@pytest.mark.parametrize(
    "content",
    [
        None,
        [],
        False,
        "SCQ",
        {},
        {"question_type": [], "options": [], "stem": [{"kind": {}}]},
        {"question_type": "SCQ", "options": "four", "solution": [False, None]},
        {"question_type": "INTEGER", "options": [], "statements": [], "left": [], "right": []},
        {"question_type": "MATCHING", "left": 4, "right": {}, "options": True},
        {"question_type": "MULTIPLE_STATEMENT", "statements": "three"},
    ],
)
def test_unknown_or_inapplicable_counts(content: object) -> None:
    facts = structure_facts(content)
    assert facts.option_count is None and facts.statement_count is None
    assert facts.list_rows is None and facts.list_cols is None
    assert not facts.has_picture and facts.char_count == 0


def test_matching_dimensions_are_independent() -> None:
    content = ready("MATCHING")
    content["left"] *= 2
    content["right"].append({"id": "R5", "content": []})
    facts = structure_facts(content)
    assert (facts.option_count, facts.list_rows, facts.list_cols) == (4, 4, 5)
    content.update(left=[], right=None)
    facts = structure_facts(content)
    assert (facts.list_rows, facts.list_cols) == (0, None)


def test_image_inside_an_option_and_normalized_search_text() -> None:
    content = ready("SCQ")
    content["options"][0]["content"] = [{"kind": "image", "alt_text": "blue   star"}]
    content["solution"] = [{"kind": "paragraph", "text": "Cafe\u0301"}]
    facts = structure_facts(content)
    assert facts.has_picture
    assert facts.char_count == len("What is 2 + 3? blue star 5 6 7 Café")


def test_picture_after_the_search_cap_still_counts() -> None:
    content = {
        "stem": [{"kind": "paragraph", "text": "x" * (MAX_TEXT + 1)}],
        "solution": [{"kind": "image"}],
    }
    facts = structure_facts(content)
    assert facts.has_picture and facts.char_count == MAX_TEXT


def test_nested_and_circular_junk_does_not_recurse_forever() -> None:
    blocks: list[object] = []
    blocks.append({"kind": "list", "items": [blocks]})
    content = {"stem": blocks}
    assert not structure_facts(content).has_picture
    blocks.append({"kind": "table", "rows": [[[{"kind": "image"}]]]})
    assert structure_facts(content).has_picture
