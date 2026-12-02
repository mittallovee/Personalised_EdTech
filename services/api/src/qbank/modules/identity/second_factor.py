"""A platform admin's second factor: enrol, check a code, use a recovery code (M8 8a, ADR-0027).

This file does the parts that need the master key (sealing and opening the secret) and the parts
that are code rules (what a code is, which recovery code shapes are valid). Everything that decides
"is this session now verified" happens inside the ``auth_second_factor_*`` database functions
(migration 0049): the runtime role cannot read the secret tables or write ``second_factor_at``.

Nothing here raises for a wrong code. A wrong code must be counted and **committed** before the
caller answers with an error (the same lesson as the password lockout), so the functions return a
result and the route decides what to say.

The routes are in ``second_factor_api.py``; the sign-in gate is in ``core.auth`` (ADR-0027).
"""

import base64
import io
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

import segno
from sqlalchemy import text
from sqlalchemy.orm import Session

from qbank.core.db import Database
from qbank.core.secretbox import Keyring, Sealed
from qbank.core.security import hash_token
from qbank.core.tenancy import TenantContext
from qbank.modules.audit.public import record_event
from qbank.modules.identity import totp

MAX_FAILURES = 5  # wrong codes in a row before the check locks
LOCK_MINUTES = 15
RECOVERY_CODE_COUNT = 10
_RECOVERY_ALPHABET = (
    "abcdefghjkmnpqrstuvwxyz23456789"  # no i, l, o, 0 or 1: easy to misread on paper
)
_RECOVERY_LENGTH = 16  # about 79 bits
_GROUP = 4


class SecondFactorUnavailable(Exception):
    """No master key is configured, so a secret cannot be sealed or opened (ADR-0027)."""


class Check(StrEnum):
    OK = "OK"
    WRONG = "WRONG"  # the code did not fit, or was already used: counted as a failure
    LOCKED = "LOCKED"  # too many wrong codes recently: the code was not even looked at
    NOT_ENROLLED = "NOT_ENROLLED"  # no confirmed factor for this user


@dataclass(frozen=True, slots=True)
class Enrolment:
    secret: str  # shown once for typing into an app; never stored in the clear
    uri: str  # what the QR code carries


@dataclass(frozen=True, slots=True)
class Status:
    enrolled: bool  # a confirmed factor exists
    pending: bool  # an enrolment was started and not confirmed
    locked_until: datetime | None
    recovery_remaining: int


def _context(user_id: UUID) -> str:
    # Bound into the sealed value, so a secret copied to another user's row does not open.
    return f"second-factor|{user_id}"


def _keyring(keyring: Keyring | None) -> Keyring:
    if keyring is None:
        raise SecondFactorUnavailable("AI_KEYS_MASTER_KEY is not set")
    return keyring


def _now() -> datetime:
    return datetime.now(UTC)


# --- Recovery codes ----------------------------------------------------------------------------


def new_recovery_codes() -> list[str]:
    """Ten fresh codes as people will read them (``abcd-efgh-jkmn-pqrs``)."""
    codes = []
    for _ in range(RECOVERY_CODE_COUNT):
        raw = "".join(secrets.choice(_RECOVERY_ALPHABET) for _ in range(_RECOVERY_LENGTH))
        codes.append("-".join(raw[i : i + _GROUP] for i in range(0, _RECOVERY_LENGTH, _GROUP)))
    return codes


def normalise_recovery_code(code: str) -> str | None:
    """A code as typed (any case, hyphens and spaces optional), or None if it cannot be one."""
    raw = code.strip().lower().replace("-", "").replace(" ", "")
    if len(raw) != _RECOVERY_LENGTH or any(char not in _RECOVERY_ALPHABET for char in raw):
        return None
    return raw


def hash_recovery_code(code: str) -> str | None:
    """What is stored for a code, or None when what was typed cannot be a code."""
    raw = normalise_recovery_code(code)
    return hash_token(raw) if raw is not None else None


# --- Reading ----------------------------------------------------------------------------------


def status(session: Session, user_id: UUID) -> Status:
    row = session.execute(
        text("SELECT * FROM auth_second_factor_get(:user_id)"), {"user_id": user_id}
    ).first()
    if row is None:
        return Status(False, False, None, 0)
    return Status(
        enrolled=row.confirmed_at is not None,
        pending=row.confirmed_at is None,
        locked_until=row.locked_until if row.locked_until and row.locked_until > _now() else None,
        recovery_remaining=row.recovery_remaining,
    )


# --- Enrolling --------------------------------------------------------------------------------


def begin_enrolment(
    session: Session, keyring: Keyring | None, user_id: UUID, account_label: str
) -> Enrolment | None:
    """Make a secret and keep it sealed. None: not a platform admin, or already enrolled.

    Calling it again before the first code is confirmed starts over with a new secret.
    """
    sealed = _keyring(keyring)
    secret = totp.new_secret()
    box = sealed.seal(secret, context=_context(user_id))
    stored = session.execute(
        text("SELECT auth_second_factor_begin(:user_id, :ciphertext, :nonce, :key_id)"),
        {
            "user_id": user_id,
            "ciphertext": box.ciphertext,
            "nonce": box.nonce,
            "key_id": box.key_id,
        },
    ).scalar_one()
    if not stored:
        return None
    return Enrolment(secret, totp.otpauth_uri(secret, account_label))


def _open_secret(session: Session, keyring: Keyring | None, user_id: UUID) -> tuple[str, Any]:
    row = session.execute(
        text("SELECT * FROM auth_second_factor_get(:user_id)"), {"user_id": user_id}
    ).first()
    if row is None:
        raise LookupError("no second factor for this user")
    secret = _keyring(keyring).open(
        Sealed(bytes(row.ciphertext), bytes(row.nonce), row.key_id), context=_context(user_id)
    )
    return secret, row


def register_failure(session: Session, user_id: UUID) -> None:
    session.execute(
        text("SELECT auth_second_factor_register_failure(:user_id, :max, :lock_for)"),
        {"user_id": user_id, "max": MAX_FAILURES, "lock_for": f"{LOCK_MINUTES} minutes"},
    )


def confirm_enrolment(
    session: Session,
    keyring: Keyring | None,
    user_id: UUID,
    session_id: UUID,
    code: str,
    *,
    now: float | None = None,
) -> tuple[Check, list[str]]:
    """Check the first code. On success the factor is on, the session is verified, and the
    recovery codes come back (the only time they are shown); otherwise the check and no codes."""
    try:
        secret, row = _open_secret(session, keyring, user_id)
    except LookupError:
        return Check.NOT_ENROLLED, []
    if row.confirmed_at is not None:
        return Check.NOT_ENROLLED, []  # already on: the way in is a code at sign-in, not this
    if row.locked_until is not None and row.locked_until > _now():
        return Check.LOCKED, []
    step = totp.matching_step(secret, code, now=_clock(now))
    if step is None:
        register_failure(session, user_id)
        return Check.WRONG, []
    codes = new_recovery_codes()
    hashes = [hash_recovery_code(c) for c in codes]
    done = session.execute(
        text("SELECT auth_second_factor_confirm(:user_id, :session_id, :step, :hashes)"),
        {"user_id": user_id, "session_id": session_id, "step": step, "hashes": hashes},
    ).scalar_one()
    return (Check.OK, codes) if done else (Check.LOCKED, [])


# --- Signing in -------------------------------------------------------------------------------


def verify_code(
    session: Session,
    keyring: Keyring | None,
    user_id: UUID,
    session_id: UUID,
    code: str,
    *,
    now: float | None = None,
) -> Check:
    """Check a 6-digit code for a confirmed factor and, if right, mark the session verified."""
    try:
        secret, row = _open_secret(session, keyring, user_id)
    except LookupError:
        return Check.NOT_ENROLLED
    if row.confirmed_at is None:
        return Check.NOT_ENROLLED
    if row.locked_until is not None and row.locked_until > _now():
        return Check.LOCKED
    step = totp.matching_step(
        secret,
        code,
        now=_clock(now),
        after_step=row.last_used_step,
    )
    if step is None:
        register_failure(session, user_id)
        return Check.WRONG
    accepted = session.execute(
        text("SELECT auth_second_factor_accept(:user_id, :session_id, :step)"),
        {"user_id": user_id, "session_id": session_id, "step": step},
    ).scalar_one()
    if not accepted:  # another request used this step, or the check just locked
        return Check.WRONG
    return Check.OK


def use_recovery_code(session: Session, user_id: UUID, session_id: UUID, code: str) -> int | None:
    """Sign in with a recovery code. Returns how many are left, or None if it did not work."""
    hashed = hash_recovery_code(code)
    if hashed is None:
        return None
    left = session.execute(
        text("SELECT auth_recovery_code_use(:user_id, :session_id, :hash)"),
        {"user_id": user_id, "session_id": session_id, "hash": hashed},
    ).scalar_one()
    return None if left < 0 else int(left)


def replace_recovery_codes(session: Session, user_id: UUID) -> list[str] | None:
    """Ten new codes, replacing all the old ones. None if there is no confirmed factor."""
    codes = new_recovery_codes()
    done = session.execute(
        text("SELECT auth_recovery_codes_replace(:user_id, :hashes)"),
        {"user_id": user_id, "hashes": [hash_recovery_code(c) for c in codes]},
    ).scalar_one()
    return codes if done else None


def _clock(now: float | None) -> float:
    return _now().timestamp() if now is None else now


# --- The QR picture and the operator's reset ---------------------------------------------------


def qr_png_base64(uri: str) -> str:
    """The enrolment link as a QR code picture (PNG, base64), drawn here in pure Python.

    A picture, never markup, so nothing in it can run in the browser."""
    buffer = io.BytesIO()
    segno.make(uri, error="m").save(buffer, kind="png", scale=5, border=3)
    return base64.b64encode(buffer.getvalue()).decode()


def reset(owner_database: Database, email: str) -> bool:
    """Remove a platform admin's second factor and recovery codes and end all their sessions.

    The operator's way back when the phone and the recovery codes are both lost (ADR-0027). Run as
    the table owner by ``qbank reset-platform-2fa``; the person must enrol again at next sign-in.
    False when no platform admin has this email."""
    with owner_database.transaction(TenantContext(is_platform=True)) as session:
        user_id = session.scalar(
            text(
                "SELECT e.user_id FROM account_emails e JOIN platform_roles r"
                " ON r.user_id = e.user_id WHERE e.email = :email"
            ),
            {"email": email.strip().lower()},
        )
        if user_id is None:
            return False
        session.execute(text("DELETE FROM user_recovery_codes WHERE user_id = :u"), {"u": user_id})
        session.execute(text("DELETE FROM user_second_factors WHERE user_id = :u"), {"u": user_id})
        session.execute(
            text(
                "UPDATE sessions SET revoked_at = now() WHERE user_id = :u AND revoked_at IS NULL"
            ),
            {"u": user_id},
        )
        record_event(
            session,
            action="PLATFORM_2FA_RESET",
            entity_type="user",
            entity_id=user_id,
            organization_id=None,
            actor_user_id=None,
            actor_is_platform=True,
        )
    return True


def reseal_all(
    session: Session, keyring: Keyring, *, user_id: UUID | None = None
) -> tuple[int, int]:
    """Seal every stored secret again under the current master key (key rotation, ADR-0023).

    Run by ``qbank rotate-ai-keys`` as the table owner, together with the AI keys. Returns
    (resealed, already current). Raises ``KeyUnreadable`` if a secret does not open, and then the
    caller must change nothing. ``user_id`` limits it to one person's secret (a repair, or a test
    sharing a database with secrets sealed under other keys).
    """
    resealed = current = 0
    rows = session.execute(
        text(
            "SELECT user_id, ciphertext, nonce, key_id FROM user_second_factors"
            " WHERE (CAST(:only AS uuid) IS NULL OR user_id = CAST(:only AS uuid))"
        ),
        {"only": user_id},
    ).all()
    for row in rows:
        if row.key_id == keyring.current_id:
            current += 1
            continue
        context = _context(row.user_id)
        secret = keyring.open(
            Sealed(bytes(row.ciphertext), bytes(row.nonce), row.key_id), context=context
        )
        box = keyring.seal(secret, context=context)
        session.execute(
            text(
                "UPDATE user_second_factors SET ciphertext = :c, nonce = :n, key_id = :k,"
                " updated_at = now() WHERE user_id = :u"
            ),
            {"c": box.ciphertext, "n": box.nonce, "k": box.key_id, "u": row.user_id},
        )
        resealed += 1
    return resealed, current
