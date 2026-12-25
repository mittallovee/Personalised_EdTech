import pytest

from qbank.core.codes import ALPHABET, CODE_LENGTH, generate_code, normalize_code
from qbank.core.errors import ValidationFailed


def test_alphabet_is_crockford_base32() -> None:
    assert len(ALPHABET) == 32
    assert not set("ILOU") & set(ALPHABET)


def test_codes_are_six_characters() -> None:
    assert len(generate_code()) == 6


def test_generated_codes_use_only_the_alphabet() -> None:
    codes = {generate_code() for _ in range(2000)}

    assert all(len(code) == CODE_LENGTH and set(code) <= set(ALPHABET) for code in codes)
    assert len(codes) >= 1999  # about 1 in 500 runs sees one repeat in 32^6


@pytest.mark.parametrize(
    ("typed", "expected"),
    [
        ("7k2m9p", "7K2M9P"),
        (" 7K2-M9P ", "7K2M9P"),
        ("O0IL12", "001112"),  # O reads as 0, I and L as 1
    ],
)
def test_typed_codes_are_normalised(typed: str, expected: str) -> None:
    assert normalize_code(typed) == expected


# "7K2M9PQX" is the length codes had before ADR-0037.
@pytest.mark.parametrize("typed", ["7K2M9", "7K2M9PQ", "7K2M9PQX", "7K2M9U", "7K2M9!", ""])
def test_invalid_codes_are_rejected(typed: str) -> None:
    with pytest.raises(ValidationFailed):
        normalize_code(typed)
