"""The demo provider reads a page from its own text, in the format the extraction expects (M9 9e).

The browser tests rely on a few simple conventions so a made-up paper and its key can be told apart.
Whatever the demo says must be accepted by the same reader as a real model's answer.
"""

from typing import Any

from qbank.modules.ai.providers.base import StructuredRequest
from qbank.modules.ai.providers.demo import DemoProvider
from qbank.modules.ingestion.extract.prompt import build_request
from qbank.modules.ingestion.extract.schema import read_page


def read(text: str | None, pictures: tuple[bytes, ...] = ()) -> dict[str, Any]:
    request: StructuredRequest = build_request(
        model_id="demo", page_no=1, text=text, pictures=pictures
    )
    return DemoProvider().generate_structured("key", request).data


def test_a_numbered_paper_gives_a_question_for_each_number_and_its_title() -> None:
    data = read("Title: Demo Mock 1\n1. What is 2 plus 3?\n2. A ball falls\nA closing line")
    reading = read_page(data)  # accepted by the real reader
    assert (reading.page_kind, reading.paper_title) == ("QUESTIONS", "Demo Mock 1")
    assert [(c.printed_number, c.content["stem"][0]["text"]) for c in reading.candidates] == [
        ("1", "What is 2 plus 3?"),
        ("2", "A ball falls"),
    ]
    assert all("answer" not in c.content for c in reading.candidates)  # the paper prints none


def test_an_answer_key_page_gives_entries_and_no_questions() -> None:
    reading = read_page(read("Answer key\nTitle: Demo Mock 1\n1. B\n2: c\n3) 4 a note\nnot a line"))
    assert (reading.page_kind, reading.paper_title) == ("ANSWER_KEY", "Demo Mock 1")
    assert reading.candidates == []
    assert [(e.number, e.answer_text) for e in reading.entries] == [
        ("1", "B"),
        ("2", "C"),
        ("3", "4"),
    ]
    assert reading.entries[2].solution_text == "a note"


def test_a_plain_page_is_read_as_before_one_question_from_the_first_line() -> None:
    reading = read_page(read("What is 2 plus 3?"))
    (only,) = reading.candidates
    assert only.printed_number is None and only.content["answer"] == {"option_id": "B"}
    assert reading.paper_title is None


def test_a_page_with_nothing_on_it_has_no_questions() -> None:
    reading = read_page(read(None))
    assert reading.candidates == [] and reading.no_questions is True
