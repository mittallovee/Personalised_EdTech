"""Time-based one-time codes, the six digits an authenticator app shows (RFC 6238, ADR-0027).

Only the standard library. A code is HMAC-SHA1 over a counter, cut down to a few digits (RFC 4226);
the counter is the number of 30-second steps since 1970. Nothing here touches the database: the
secret comes in, a yes or no (and the step that matched) goes out.

SHA-1 is what every authenticator app uses by default. It is safe here because the secret is
random and never leaves the server after enrolment; the weakness of SHA-1 is about collisions, not
about this use.
"""

import base64
import hashlib
import hmac
import secrets
import struct
from urllib.parse import quote

STEP_SECONDS = 30
DIGITS = 6
SECRET_BYTES = 20  # 160 bits, the size the RFC recommends for SHA-1
DRIFT_STEPS = 1  # a code from one step before or after the server's clock still counts
ISSUER = "Qbank"


def new_secret() -> str:
    """A fresh secret as the base32 text authenticator apps expect (no padding)."""
    return base64.b32encode(secrets.token_bytes(SECRET_BYTES)).decode().rstrip("=")


def _key(secret: str) -> bytes:
    text = secret.strip().replace(" ", "").upper()
    return base64.b32decode(text + "=" * (-len(text) % 8))


def step_at(unix_time: float) -> int:
    """The 30-second step a moment falls in."""
    return int(unix_time // STEP_SECONDS)


def code_for_step(secret: str, step: int, digits: int = DIGITS) -> str:
    """The code for one step (RFC 4226 section 5.3: HMAC, dynamic truncation, remainder)."""
    digest = hmac.new(_key(secret), struct.pack(">Q", step), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    number = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(number % 10**digits).zfill(digits)


def normalise_code(code: str) -> str | None:
    """The six digits a person typed (apps show ``123 456``, so spaces are fine), else None."""
    cleaned = code.replace(" ", "").replace("-", "")
    return cleaned if len(cleaned) == DIGITS and cleaned.isascii() and cleaned.isdigit() else None


def matching_step(secret: str, code: str, *, now: float, after_step: int = 0) -> int | None:
    """The step this code is valid for, or None.

    Only steps **after** ``after_step`` count: that is the last step already accepted, so a code
    seen once cannot be used again (replay). Every candidate is compared even after a match, so
    the time taken does not tell which one fitted.
    """
    typed = normalise_code(code)
    if typed is None:
        return None
    current = step_at(now)
    found: int | None = None
    for step in range(current - DRIFT_STEPS, current + DRIFT_STEPS + 1):
        matches = hmac.compare_digest(code_for_step(secret, step), typed)
        if matches and step > after_step:
            found = step
    return found


def otpauth_uri(secret: str, account: str) -> str:
    """The link a QR code carries; apps read the secret, the name and the issuer from it."""
    label = f"{quote(ISSUER, safe='')}:{quote(account, safe='')}"
    return (
        f"otpauth://totp/{label}?secret={secret}&issuer={quote(ISSUER, safe='')}"
        f"&algorithm=SHA1&digits={DIGITS}&period={STEP_SECONDS}"
    )
