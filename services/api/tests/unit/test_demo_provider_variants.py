"""The demo provider answers "Make variants" (M11, test T99's set-up): its variants pass the same
checks as a real model's, differ from the source and from each other, and keep to the source's
format. Pure: no database."""

import copy
from typing import Any

import pytest

from qbank.modules.ai.providers.base import ProviderError
from qbank.modules.ai.providers.demo import DemoProvider
from qbank.modules.ai.variants_prompt import Dropped, build_request, read_answer
from tests.unit.test_question_content import FIXTURES

SOURCE: dict[str, Any] = copy.deepcopy(FIXTURES["SCQ"]["ready"])


def ask(question_type: str = "SCQ", difficulty: int | None = None) -> dict[str, Any]:
    request = build_request(
        model_id="demo-small",
        source=SOURCE,
        question_type=question_type,
        difficulty=difficulty,
        instruction="Change the numbers.",
    )
    return DemoProvider().generate_structured("key", request).data


def test_demo_variants_pass_the_checks_and_differ_from_each_other() -> None:
    seen: set[str] = set()
    made = [
        read_answer(ask(), source=SOURCE, question_type="SCQ", difficulty=4, seen=seen)
        for _ in range(3)
    ]
    stems = [variant["stem"][0]["text"] for variant in made]
    assert len(set(stems)) == 3 and all("(demo variant " in stem for stem in stems)
    assert all(variant["metadata"]["difficulty"] == 4 for variant in made)


def test_a_demo_variant_is_not_the_source() -> None:
    variant = read_answer(ask(), source=SOURCE, question_type="SCQ", difficulty=None, seen=set())
    assert variant["stem"] != SOURCE["stem"]


def test_another_format_has_no_demo_answer() -> None:
    with pytest.raises(ProviderError):
        ask("INTEGER")


def test_the_demo_answer_is_still_checked() -> None:
    data = ask()
    data["content_json"] = data["content_json"].replace('"SCQ"', '"MCQ"', 1)
    with pytest.raises(Dropped):
        read_answer(data, source=SOURCE, question_type="SCQ", difficulty=None, seen=set())
