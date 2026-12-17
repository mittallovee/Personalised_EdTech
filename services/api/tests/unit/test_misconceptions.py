"""Q-05: a wrong option may name the mistake it targets."""

import copy
import json
from pathlib import Path
from typing import Any

from qbank.modules.ai.operations.base import question_json
from qbank.modules.questions.public import validate_content

_FIXTURES = json.loads(
    (Path(__file__).parents[1] / "fixtures" / "spec_v1_questions.json").read_text(encoding="utf-8")
)


def question(kind: str = "SCQ", **tags: Any) -> dict[str, Any]:
    content: dict[str, Any] = copy.deepcopy(_FIXTURES[kind]["ready"])
    for option in content["options"]:
        if option["id"] in tags:
            option["misconception"] = tags[option["id"]]
    return content


def codes(content: dict[str, Any]) -> list[str]:
    return sorted(f.code for f in validate_content(content))


def test_tags_are_optional_and_accepted() -> None:
    assert codes(question()) == []
    assert codes(question(A="Sign error", C="Added twice", D="Wrong formula")) == []
    assert codes(question("MATCHING", B="Swapped", C="Swapped", D="Swapped")) == []


def test_partly_tagged_points_at_the_rest() -> None:
    assert codes(question(A="Sign error")) == ["MISCONCEPTION_MISSING"] * 2


def test_the_correct_option_should_have_none() -> None:
    assert codes(question(B="Nonsense")) == ["CORRECT_OPTION_HAS_MISCONCEPTION"]


def test_a_tag_must_be_short_text() -> None:
    assert "MISCONCEPTION_INVALID" in codes(question(A="x" * 201))
    assert "MISCONCEPTION_INVALID" in codes(question(A=["list"]))


def test_a_model_solving_the_question_never_sees_the_tags() -> None:
    content = question(A="Sign error")
    assert "Sign error" not in question_json(content, ("metadata", "answer", "solution"))
    assert "Sign error" in question_json(content, ("metadata",))
