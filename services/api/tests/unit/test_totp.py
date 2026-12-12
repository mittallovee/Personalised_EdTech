"""T65: the one-time code of the authenticator app (B-12, ADR-0027)."""

import base64

import pytest

from qbank.modules.identity import second_factor, totp

# RFC 6238 appendix B, HMAC-SHA1, secret "12345678901234567890", 8 digits: (unix time, code).
RFC_SECRET = base64.b32encode(b"12345678901234567890").decode().rstrip("=")
RFC_VECTORS = [
    (59, "94287082"),
    (1111111109, "07081804"),
    (1111111111, "14050471"),
    (1234567890, "89005924"),
    (2000000000, "69279037"),
    (20000000000, "65353130"),
]


@pytest.mark.parametrize(("unix_time", "expected"), RFC_VECTORS)
def test_the_published_rfc_6238_vectors(unix_time: int, expected: str) -> None:
    step = totp.step_at(unix_time)
    assert totp.code_for_step(RFC_SECRET, step, digits=8) == expected


@pytest.mark.parametrize(("unix_time", "expected"), RFC_VECTORS)
def test_six_digit_codes_are_the_last_six_of_the_rfc_codes(unix_time: int, expected: str) -> None:
    assert totp.code_for_step(RFC_SECRET, totp.step_at(unix_time)) == expected[-6:]


def test_a_secret_is_random_base32_that_apps_accept() -> None:
    first, second = totp.new_secret(), totp.new_secret()
    assert first != second
    assert len(first) == 32 and first.isalnum() and first.isupper()
    assert len(base64.b32decode(first)) == totp.SECRET_BYTES


def test_the_right_code_matches_its_step() -> None:
    now = 1_700_000_015.0
    step = totp.step_at(now)
    code = totp.code_for_step(RFC_SECRET, step)
    assert totp.matching_step(RFC_SECRET, code, now=now) == step


def test_a_code_shown_with_a_space_is_accepted() -> None:
    now = 1_700_000_015.0
    code = totp.code_for_step(RFC_SECRET, totp.step_at(now))
    assert totp.matching_step(RFC_SECRET, f"{code[:3]} {code[3:]}", now=now) is not None


def test_one_step_of_clock_drift_either_way_is_accepted_but_not_two() -> None:
    now = 1_700_000_015.0
    step = totp.step_at(now)
    for offset in (-1, 0, 1):
        code = totp.code_for_step(RFC_SECRET, step + offset)
        assert totp.matching_step(RFC_SECRET, code, now=now) == step + offset
    for offset in (-2, 2):
        code = totp.code_for_step(RFC_SECRET, step + offset)
        assert totp.matching_step(RFC_SECRET, code, now=now) is None


def test_a_step_already_used_cannot_be_used_again() -> None:
    now = 1_700_000_015.0
    step = totp.step_at(now)
    code = totp.code_for_step(RFC_SECRET, step)
    assert totp.matching_step(RFC_SECRET, code, now=now, after_step=step - 1) == step
    assert totp.matching_step(RFC_SECRET, code, now=now, after_step=step) is None
    # An earlier code is refused too: steps only move forward.
    earlier = totp.code_for_step(RFC_SECRET, step - 1)
    assert totp.matching_step(RFC_SECRET, earlier, now=now, after_step=step) is None


FULL_WIDTH_DIGITS = "\uff11\uff12\uff13\uff14\uff15\uff16"  # look like digits, are not ASCII


@pytest.mark.parametrize(
    "typed", ["", "12345", "1234567", "abcdef", "12 34 5", FULL_WIDTH_DIGITS, "-"]
)
def test_something_that_is_not_six_digits_never_matches(typed: str) -> None:
    assert totp.matching_step(RFC_SECRET, typed, now=1_700_000_015.0) is None


def test_the_qr_link_carries_secret_name_and_issuer() -> None:
    uri = totp.otpauth_uri("ABCDEFGH", "admin@example.com")
    assert uri.startswith("otpauth://totp/Qbank:admin%40example.com?")
    assert "secret=ABCDEFGH" in uri and "issuer=Qbank" in uri
    assert "algorithm=SHA1" in uri and "digits=6" in uri and "period=30" in uri


def test_a_name_cannot_break_out_of_the_link() -> None:
    uri = totp.otpauth_uri("ABCDEFGH", "a b&secret=EVIL")
    assert uri.count("secret=") == 1
    assert "EVIL" not in uri.split("?", 1)[1]


def test_recovery_codes_are_ten_distinct_readable_codes() -> None:
    codes = second_factor.new_recovery_codes()
    assert len(codes) == len(set(codes)) == second_factor.RECOVERY_CODE_COUNT
    for code in codes:
        assert len(code) == 19 and code.count("-") == 3
        assert second_factor.normalise_recovery_code(code) is not None


def test_a_recovery_code_is_stored_only_as_a_hash_and_typing_style_does_not_matter() -> None:
    code = second_factor.new_recovery_codes()[0]
    stored = second_factor.hash_recovery_code(code)
    assert stored is not None and len(stored) == 64 and code.replace("-", "") not in stored
    assert second_factor.hash_recovery_code(code.upper()) == stored
    assert second_factor.hash_recovery_code(code.replace("-", " ")) == stored


@pytest.mark.parametrize("typed", ["", "abcd-efgh", "abcd-efgh-jkmn-pqr0", "abcd-efgh-jkmn-pqrsx"])
def test_something_that_cannot_be_a_recovery_code_is_refused(typed: str) -> None:
    assert second_factor.hash_recovery_code(typed) is None
