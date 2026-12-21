"""The rules for extras: which keys exist and what each may hold (M14 14c, L-02)."""

from typing import Any

import pytest

from qbank.core.errors import ValidationFailed
from qbank.modules.questions.extras_registry import (
    LABELS,
    check_key,
    check_value,
    is_copied,
)


@pytest.mark.parametrize("key", [*LABELS, "flag.tags_unreviewed", "src.paper", "qc.by", "tmp.x_1"])
def test_known_keys_are_accepted(key: str) -> None:
    check_key(key)


@pytest.mark.parametrize(
    ("key", "code"),
    [
        ("Time.est_s", "EXTRA_KEY_INVALID"),
        ("time..est", "EXTRA_KEY_INVALID"),
        ("1abc", "EXTRA_KEY_INVALID"),
        ("a" * 61, "EXTRA_KEY_INVALID"),
        ("time.est", "EXTRA_KEY_UNKNOWN"),  # a typo of a registered label
        ("whatever", "EXTRA_KEY_UNKNOWN"),
        ("flag.", "EXTRA_KEY_INVALID"),
        ("src.", "EXTRA_KEY_INVALID"),
    ],
)
def test_bad_keys_are_refused_with_a_code(key: str, code: str) -> None:
    with pytest.raises(ValidationFailed) as raised:
        check_key(key)
    assert raised.value.code == code


@pytest.mark.parametrize(
    ("key", "value", "stored"),
    [
        ("time.est_s", 90, 90),
        ("calc.use", "HIGH", "HIGH"),
        ("skills", [" Vectors ", "vectors", "Graphs"], ["graphs", "vectors"]),
        ("misconception", "  thinks heavier falls faster ", "thinks heavier falls faster"),
        (
            "flag.no_answer",
            {"blocking": True, "note": " add the key "},
            {"blocking": True, "note": "add the key"},
        ),
        ("flag.note_only", {"blocking": False}, {"blocking": False, "note": ""}),
        ("tmp.batch", {"n": 3, "ids": [1, 2]}, {"n": 3, "ids": [1, 2]}),
        ("src.paper", "JEE Main 2019", "JEE Main 2019"),
    ],
)
def test_good_values_are_cleaned_and_returned(key: str, value: Any, stored: Any) -> None:
    assert check_value(key, value) == stored


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("time.est_s", 5),
        ("time.est_s", 3601),
        ("time.est_s", "90"),
        ("time.est_s", True),
        ("calc.use", "VERY_HIGH"),
        ("skills", []),
        ("skills", ["a"] * 6),
        ("skills", [""]),
        ("misconception", "x" * 501),
        ("steps.typical", 0),
        ("flag.x", "blocking"),
        ("flag.x", {"blocking": "yes"}),
        ("flag.x", {"blocking": True, "extra": 1}),
        ("flag.x", {"blocking": True, "note": "n" * 201}),
        ("tmp.x", None),
    ],
)
def test_wrong_values_are_refused(key: str, value: Any) -> None:
    with pytest.raises(ValidationFailed) as raised:
        check_value(key, value)
    assert raised.value.code == "EXTRA_VALUE_INVALID"


def test_a_note_over_4_kb_is_refused() -> None:
    with pytest.raises(ValidationFailed) as raised:
        check_value("tmp.big", "x" * 5000)
    assert raised.value.code == "EXTRA_VALUE_TOO_LARGE"


def test_only_registered_labels_are_copied_with_a_question() -> None:
    assert is_copied("time.est_s") and is_copied("skills")
    assert not is_copied("flag.no_answer")
    assert not is_copied("src.paper")
    assert not is_copied("tmp.x")
    assert not is_copied("unknown")
