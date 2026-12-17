"""Q-08: the answer formula is worked out safely and exactly."""

from decimal import Decimal

import pytest

from qbank.core.formula import FormulaError, evaluate, parse

NAMES = {"u": Decimal("0.1"), "a": Decimal("0.2"), "t": Decimal(3)}


@pytest.mark.parametrize(
    ("formula", "expected"),
    [
        ("u + a", "0.30"),
        ("u + a * t", "0.70"),
        ("a * t ** 2 / 2", "0.90"),
        ("sqrt(t * t)", "3.00"),
        ("sin(rad(30))", "0.50"),
        ("cos(pi)", "-1.00"),
        ("-abs(-t)", "-3.00"),
    ],
)
def test_values(formula: str, expected: str) -> None:
    assert evaluate(parse(formula), NAMES).quantize(Decimal("0.01")) == Decimal(expected)


@pytest.mark.parametrize(
    "formula",
    [
        "__import__('os')",
        "open('x')",
        "u.real",
        "[u]",
        "u if a else t",
        "v + 1",
        "1 / (t - 3)",
        "t ** 100",
        "9 ** 9 ** 9",
        "sqrt(-1)",
        "u +",
        "1" * 300,
        "'a' * 3",
        "True + 1",
    ],
)
def test_refused(formula: str) -> None:
    with pytest.raises(FormulaError):
        evaluate(parse(formula), NAMES)
