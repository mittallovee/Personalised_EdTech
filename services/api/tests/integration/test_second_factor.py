"""T69 (part): the second-factor tables and functions of migration 0049 (B-12, ADR-0027).

What is proved here: the runtime role cannot read the secrets or mark a session verified itself; a
code works once; five wrong codes lock; a recovery code works once and also while locked; a sealed
secret does not open for another user; only platform admins can enrol.
"""

import os
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from qbank.core.db import Database
from qbank.core.ids import new_id
from qbank.core.secretbox import Keyring, KeyUnreadable
from qbank.core.security import hash_token
from qbank.core.tenancy import TenantContext
from qbank.modules.identity import second_factor, totp
from qbank.modules.identity.models import User, UserSession
from qbank.modules.identity.second_factor import Check
from qbank.modules.identity.service import create_platform_admin

PLATFORM = TenantContext(is_platform=True)
NEW_FUNCTIONS = (
    "auth_second_factor_get(uuid)",
    "auth_second_factor_begin(uuid, bytea, bytea, text)",
    "auth_second_factor_confirm(uuid, uuid, bigint, text[])",
    "auth_second_factor_accept(uuid, uuid, bigint)",
    "auth_second_factor_register_failure(uuid, integer, interval)",
    "auth_recovery_code_use(uuid, uuid, text)",
    "auth_recovery_codes_replace(uuid, text[])",
    "auth_find_session(text)",
)
START = 1_700_000_000.0  # a fixed moment, so the codes in a test are known


@pytest.fixture
def keyring() -> Keyring:
    return Keyring("k1", {"k1": os.urandom(32)})


def make_admin(owner_db: Database) -> UUID:
    email = f"admin-{secrets.token_hex(5)}@example.com"
    return create_platform_admin(owner_db, email, "Admin", "correct horse battery staple")


def make_session(db: Database, user_id: UUID) -> UUID:
    """A signed-in session, written the way the app writes it (as the runtime role)."""
    now = datetime.now(UTC)
    row = UserSession(
        id=new_id(),
        user_id=user_id,
        token_hash=hash_token(secrets.token_hex(8)),
        csrf_token_hash=hash_token(secrets.token_hex(8)),
        last_seen_at=now,
        idle_expires_at=now + timedelta(hours=1),
        absolute_expires_at=now + timedelta(days=1),
    )
    with db.transaction(TenantContext(user_id=user_id)) as session:
        session.add(row)
    return row.id


def verified(owner_db: Database, session_id: UUID) -> bool:
    with owner_db.transaction(PLATFORM) as session:
        return (
            session.execute(
                text("SELECT second_factor_at IS NOT NULL FROM sessions WHERE id = :id"),
                {"id": session_id},
            ).scalar_one()
            is True
        )


def enrol(
    db: Database, owner_db: Database, keyring: Keyring, user_id: UUID
) -> tuple[str, UUID, list[str], float]:
    """An enrolled admin: (secret, the session that confirmed it, recovery codes, time used)."""
    session_id = make_session(db, user_id)
    with db.transaction(TenantContext(user_id=user_id)) as session:
        started = second_factor.begin_enrolment(session, keyring, user_id, "admin@example.com")
    assert started is not None
    now = START + 1
    code = totp.code_for_step(started.secret, totp.step_at(now))
    with db.transaction(TenantContext(user_id=user_id)) as session:
        result, codes = second_factor.confirm_enrolment(
            session, keyring, user_id, session_id, code, now=now
        )
    assert result is Check.OK and len(codes) == second_factor.RECOVERY_CODE_COUNT
    return started.secret, session_id, codes, now


def sign_in_with(
    db: Database,
    keyring: Keyring,
    user_id: UUID,
    secret: str,
    *,
    now: float,
    code: str | None = None,
) -> tuple[Check, UUID]:
    session_id = make_session(db, user_id)
    typed = code if code is not None else totp.code_for_step(secret, totp.step_at(now))
    with db.transaction(TenantContext(user_id=user_id)) as session:
        result = second_factor.verify_code(session, keyring, user_id, session_id, typed, now=now)
    return result, session_id


# --- The runtime role's limits ----------------------------------------------------------------


@pytest.mark.parametrize("table", ["user_second_factors", "user_recovery_codes"])
def test_runtime_role_cannot_read_the_secret_tables(db: Database, table: str) -> None:
    with pytest.raises(DBAPIError, match="permission denied"), db.engine.begin() as conn:
        conn.execute(text(f"SELECT * FROM {table}"))  # noqa: S608 - the table is a test constant


@pytest.mark.parametrize("function", NEW_FUNCTIONS)
def test_the_functions_are_not_public(db: Database, function: str) -> None:
    with db.engine.connect() as conn:
        public_can = conn.execute(
            text("SELECT has_function_privilege('public', :f, 'EXECUTE')"), {"f": function}
        ).scalar()
        app_can = conn.execute(
            text("SELECT has_function_privilege('qbank_app', :f, 'EXECUTE')"), {"f": function}
        ).scalar()
    assert public_can is False
    assert app_can is True


def test_the_runtime_role_cannot_mark_a_session_verified_itself(
    db: Database, owner_db: Database
) -> None:
    user_id = make_admin(owner_db)
    session_id = make_session(db, user_id)
    with (
        pytest.raises(DBAPIError, match="permission denied"),
        db.transaction(TenantContext(user_id=user_id)) as session,
    ):
        session.execute(
            text("UPDATE sessions SET second_factor_at = now() WHERE id = :id"), {"id": session_id}
        )
    assert verified(owner_db, session_id) is False


def test_the_runtime_role_cannot_create_a_session_that_is_already_verified(
    db: Database, owner_db: Database
) -> None:
    user_id = make_admin(owner_db)
    with (
        pytest.raises(DBAPIError, match="permission denied"),
        db.transaction(TenantContext(user_id=user_id)) as session,
    ):
        session.execute(
            text(
                "INSERT INTO sessions (id, user_id, token_hash, csrf_token_hash,"
                " idle_expires_at, absolute_expires_at, second_factor_at)"
                " VALUES (:id, :user, 'x', 'y', now(), now(), now())"
            ),
            {"id": new_id(), "user": user_id},
        )


def test_the_session_columns_the_app_does_use_can_still_be_written(
    db: Database, owner_db: Database
) -> None:
    user_id = make_admin(owner_db)
    session_id = make_session(db, user_id)
    later = datetime.now(UTC) + timedelta(minutes=5)
    with db.transaction(TenantContext(user_id=user_id)) as session:
        session.execute(
            text(
                "UPDATE sessions SET last_seen_at = :t, idle_expires_at = :t, revoked_at = :t,"
                " acting_organization_id = NULL WHERE id = :id"
            ),
            {"t": later, "id": session_id},
        )


def test_looking_a_session_up_says_whether_a_second_factor_was_checked(
    db: Database, owner_db: Database, keyring: Keyring
) -> None:
    user_id = make_admin(owner_db)
    session_id = make_session(db, user_id)
    token_hash = _token_hash(owner_db, session_id)
    with db.engine.connect() as conn:
        before = conn.execute(text("SELECT * FROM auth_find_session(:h)"), {"h": token_hash}).one()
    assert before.second_factor_at is None


def _token_hash(owner_db: Database, session_id: UUID) -> str:
    with owner_db.transaction(PLATFORM) as session:
        return str(
            session.execute(
                text("SELECT token_hash FROM sessions WHERE id = :id"), {"id": session_id}
            ).scalar_one()
        )


# --- Enrolling --------------------------------------------------------------------------------


def test_enrolling_marks_the_session_verified_and_gives_ten_codes_once(
    db: Database, owner_db: Database, keyring: Keyring
) -> None:
    user_id = make_admin(owner_db)
    secret, session_id, codes, _ = enrol(db, owner_db, keyring, user_id)
    assert verified(owner_db, session_id) is True
    assert len(set(codes)) == 10
    with db.transaction(TenantContext(user_id=user_id)) as session:
        state = second_factor.status(session, user_id)
    assert (state.enrolled, state.pending, state.recovery_remaining) == (True, False, 10)
    # The codes are stored only as hashes, never in the clear.
    with owner_db.transaction(PLATFORM) as session:
        stored = session.execute(
            text("SELECT code_hash FROM user_recovery_codes WHERE user_id = :u"), {"u": user_id}
        ).scalars()
        hashes = set(stored)
    assert hashes == {second_factor.hash_recovery_code(c) for c in codes}
    assert not hashes & {c.replace("-", "") for c in codes}
    assert secret  # shown once, to type into the app


def test_the_secret_is_stored_sealed(db: Database, owner_db: Database, keyring: Keyring) -> None:
    user_id = make_admin(owner_db)
    secret, _, _, _ = enrol(db, owner_db, keyring, user_id)
    with owner_db.transaction(PLATFORM) as session:
        row = session.execute(
            text("SELECT ciphertext, nonce, key_id FROM user_second_factors WHERE user_id = :u"),
            {"u": user_id},
        ).one()
    assert secret.encode() not in bytes(row.ciphertext)
    assert row.key_id == "k1"


def test_a_wrong_first_code_does_not_switch_it_on(
    db: Database, owner_db: Database, keyring: Keyring
) -> None:
    user_id = make_admin(owner_db)
    session_id = make_session(db, user_id)
    with db.transaction(TenantContext(user_id=user_id)) as session:
        started = second_factor.begin_enrolment(session, keyring, user_id, "a@example.com")
        assert started is not None
        wrong = totp.code_for_step(totp.new_secret(), totp.step_at(START))
        result, codes = second_factor.confirm_enrolment(
            session, keyring, user_id, session_id, wrong, now=START
        )
    assert (result, codes) == (Check.WRONG, [])
    assert verified(owner_db, session_id) is False
    with db.transaction(TenantContext(user_id=user_id)) as session:
        state = second_factor.status(session, user_id)
    assert (state.enrolled, state.pending) == (False, True)


def test_only_a_platform_admin_can_enrol(
    db: Database, owner_db: Database, keyring: Keyring
) -> None:
    with owner_db.transaction(PLATFORM) as session:
        user = User(id=new_id(), display_name="Faculty")
        session.add(user)
    with db.transaction(TenantContext(user_id=user.id)) as session:
        assert second_factor.begin_enrolment(session, keyring, user.id, "f@example.com") is None
        assert second_factor.status(session, user.id).pending is False


def test_a_confirmed_factor_is_never_overwritten(
    db: Database, owner_db: Database, keyring: Keyring
) -> None:
    user_id = make_admin(owner_db)
    secret, _, _, now = enrol(db, owner_db, keyring, user_id)
    with db.transaction(TenantContext(user_id=user_id)) as session:
        assert second_factor.begin_enrolment(session, keyring, user_id, "a@example.com") is None
    # The old secret still works.
    result, _ = sign_in_with(db, keyring, user_id, secret, now=now + totp.STEP_SECONDS)
    assert result is Check.OK


def test_enrolment_needs_a_master_key(db: Database, owner_db: Database) -> None:
    user_id = make_admin(owner_db)
    with (
        pytest.raises(second_factor.SecondFactorUnavailable),
        db.transaction(TenantContext(user_id=user_id)) as session,
    ):
        second_factor.begin_enrolment(session, None, user_id, "a@example.com")


# --- Signing in -------------------------------------------------------------------------------


def test_a_right_code_verifies_the_session_and_cannot_be_replayed(
    db: Database, owner_db: Database, keyring: Keyring
) -> None:
    user_id = make_admin(owner_db)
    secret, _, _, now = enrol(db, owner_db, keyring, user_id)
    later = now + totp.STEP_SECONDS
    result, session_id = sign_in_with(db, keyring, user_id, secret, now=later)
    assert result is Check.OK and verified(owner_db, session_id) is True
    # The same code, in a new session, a moment later: refused, and the session stays unverified.
    result, second_session = sign_in_with(db, keyring, user_id, secret, now=later + 1)
    assert result is Check.WRONG and verified(owner_db, second_session) is False


def test_the_code_used_to_enrol_cannot_sign_in_afterwards(
    db: Database, owner_db: Database, keyring: Keyring
) -> None:
    user_id = make_admin(owner_db)
    secret, _, _, now = enrol(db, owner_db, keyring, user_id)
    result, session_id = sign_in_with(db, keyring, user_id, secret, now=now)
    assert result is Check.WRONG and verified(owner_db, session_id) is False


def test_a_user_without_a_factor_cannot_use_a_code(db: Database, owner_db: Database) -> None:
    user_id = make_admin(owner_db)
    session_id = make_session(db, user_id)
    with db.transaction(TenantContext(user_id=user_id)) as session:
        result = second_factor.verify_code(
            session, Keyring("k1", {"k1": os.urandom(32)}), user_id, session_id, "123456"
        )
    assert result is Check.NOT_ENROLLED


def test_five_wrong_codes_lock_even_the_right_one(
    db: Database, owner_db: Database, keyring: Keyring
) -> None:
    user_id = make_admin(owner_db)
    secret, _, _, now = enrol(db, owner_db, keyring, user_id)
    later = now + totp.STEP_SECONDS
    for _ in range(second_factor.MAX_FAILURES):
        result, _ = sign_in_with(db, keyring, user_id, secret, now=later, code="000000")
        assert result is Check.WRONG
    result, session_id = sign_in_with(db, keyring, user_id, secret, now=later)
    assert result is Check.LOCKED and verified(owner_db, session_id) is False
    with db.transaction(TenantContext(user_id=user_id)) as session:
        assert second_factor.status(session, user_id).locked_until is not None


def test_a_recovery_code_works_once_and_also_while_locked(
    db: Database, owner_db: Database, keyring: Keyring
) -> None:
    user_id = make_admin(owner_db)
    secret, _, codes, now = enrol(db, owner_db, keyring, user_id)
    later = now + totp.STEP_SECONDS
    for _ in range(second_factor.MAX_FAILURES):
        sign_in_with(db, keyring, user_id, secret, now=later, code="000000")
    session_id = make_session(db, user_id)
    with db.transaction(TenantContext(user_id=user_id)) as session:
        left = second_factor.use_recovery_code(session, user_id, session_id, codes[0].upper())
    assert left == 9 and verified(owner_db, session_id) is True
    # It also lifted the lock...
    result, _ = sign_in_with(db, keyring, user_id, secret, now=later + totp.STEP_SECONDS)
    assert result is Check.OK
    # ...and the same code does not work again.
    other = make_session(db, user_id)
    with db.transaction(TenantContext(user_id=user_id)) as session:
        again = second_factor.use_recovery_code(session, user_id, other, codes[0])
    assert again is None and verified(owner_db, other) is False


def test_a_made_up_recovery_code_does_nothing(
    db: Database, owner_db: Database, keyring: Keyring
) -> None:
    user_id = make_admin(owner_db)
    enrol(db, owner_db, keyring, user_id)
    session_id = make_session(db, user_id)
    with db.transaction(TenantContext(user_id=user_id)) as session:
        invented = second_factor.new_recovery_codes()[0]
        assert second_factor.use_recovery_code(session, user_id, session_id, invented) is None
        assert second_factor.use_recovery_code(session, user_id, session_id, "nonsense") is None
    assert verified(owner_db, session_id) is False


def test_new_recovery_codes_replace_all_the_old_ones(
    db: Database, owner_db: Database, keyring: Keyring
) -> None:
    user_id = make_admin(owner_db)
    _, _, old_codes, _ = enrol(db, owner_db, keyring, user_id)
    with db.transaction(TenantContext(user_id=user_id)) as session:
        new_codes = second_factor.replace_recovery_codes(session, user_id)
    assert new_codes is not None and not set(new_codes) & set(old_codes)
    session_id = make_session(db, user_id)
    with db.transaction(TenantContext(user_id=user_id)) as session:
        assert second_factor.use_recovery_code(session, user_id, session_id, old_codes[0]) is None
        assert second_factor.use_recovery_code(session, user_id, session_id, new_codes[0]) == 9


def test_a_secret_copied_to_another_user_does_not_open(
    db: Database, owner_db: Database, keyring: Keyring
) -> None:
    owner_of_secret, other = make_admin(owner_db), make_admin(owner_db)
    secret, _, _, now = enrol(db, owner_db, keyring, owner_of_secret)
    enrol(db, owner_db, keyring, other)
    with owner_db.transaction(PLATFORM) as session:
        session.execute(
            text(
                "UPDATE user_second_factors t SET ciphertext = s.ciphertext, nonce = s.nonce"
                " FROM user_second_factors s WHERE t.user_id = :other AND s.user_id = :src"
            ),
            {"other": other, "src": owner_of_secret},
        )
    session_id = make_session(db, other)
    code = totp.code_for_step(secret, totp.step_at(now + 60))
    with (
        pytest.raises(KeyUnreadable),
        db.transaction(TenantContext(user_id=other)) as session,
    ):
        second_factor.verify_code(session, keyring, other, session_id, code, now=now + 60)


def test_a_session_that_is_not_the_users_is_never_marked_verified(
    db: Database, owner_db: Database, keyring: Keyring
) -> None:
    user_id, someone_else = make_admin(owner_db), make_admin(owner_db)
    secret, _, _, now = enrol(db, owner_db, keyring, user_id)
    foreign = make_session(db, someone_else)
    code = totp.code_for_step(secret, totp.step_at(now + 60))
    with (
        pytest.raises(DBAPIError, match="no live session"),
        db.transaction(TenantContext(user_id=user_id)) as session,
    ):
        second_factor.verify_code(session, keyring, user_id, foreign, code, now=now + 60)
    assert verified(owner_db, foreign) is False
