"""Q-01: when a model's answer counts as the same as the key."""

from typing import Any

import pytest

from qbank.modules.ai.answer_compare import answers_agree


@pytest.mark.parametrize(
    ("kind", "key", "answer", "agrees"),
    [
        ("SCQ", {"option_id": "B"}, {"option_id": "B"}, True),
        ("SCQ", {"option_id": "B"}, {"option_id": "C"}, False),
        ("MULTI_CORRECT", {"option_ids": ["A", "C"]}, {"option_ids": ["C", "A"]}, True),
        ("MULTI_CORRECT", {"option_ids": ["A", "C"]}, {"option_ids": ["A"]}, False),
        ("INTEGER", {"value": 5}, {"value": 5}, True),
        ("SINGLE_DIGIT", {"value": "5"}, {"value": 6}, False),
        ("NUMERICAL", {"mode": "exact", "value": "2.50"}, {"mode": "exact", "value": "2.5"}, True),
        (
            "NUMERICAL",
            {"mode": "range", "lower": "9.70", "upper": "9.90"},
            {"mode": "exact", "value": "9.81"},
            True,
        ),
        (
            "NUMERICAL",
            {"mode": "exact", "value": "9.81"},
            {"mode": "range", "lower": "9.00", "upper": "10.00"},
            False,
        ),
        ("NUMERICAL", {"mode": "exact", "value": "x"}, {"mode": "exact", "value": "x"}, False),
        ("SCQ", {}, {}, False),
        ("SCQ", {"option_id": "B"}, None, False),
    ],
)
def test_agreement(kind: str, key: Any, answer: Any, agrees: bool) -> None:
    assert answers_agree(kind, key, answer) is agrees
