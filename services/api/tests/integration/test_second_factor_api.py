"""T66 and T67: the second factor for platform admins through the API (B-12, ADR-0027).

T66: a platform admin who has only given the password is refused by **every** endpoint that needs
a signed-in person, except the few that let them finish signing in. The test walks the whole API
contract, so a route added later that forgets the rule fails here.
T67: setting it up, signing in with a code, wrong codes and the lock, recovery codes, a code that
cannot be used twice, and the operator's reset.
"""

import base64
import re
import secrets
import time
from collections.abc import Iterator
from pathlib import Path
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from qbank import cli
from qbank.core.config import AppEnv, Settings
from qbank.core.db import Database
from qbank.core.secretbox import Keyring, KeyUnreadable, Sealed
from qbank.core.tenancy import TenantContext
from qbank.main import create_app
from qbank.modules.identity import second_factor, totp
from qbank.modules.identity.service import create_platform_admin
from tests.integration.conftest import (
    MEMBER_PASSWORD,
    MigratedDatabase,
    make_member,
    platform_admin,
)

ORIGIN = {"Origin": "http://localhost:3000"}
PLATFORM = TenantContext(is_platform=True)
SRC = Path(__file__).parents[2] / "src" / "qbank"
# The endpoints a platform admin may use before the second factor has been passed.
ALLOWED_WHILE_PENDING = {
    ("GET", "/api/v1/me"),
    ("POST", "/api/v1/auth/logout"),
    ("GET", "/api/v1/auth/2fa"),
    ("POST", "/api/v1/auth/2fa/enrol"),
    ("POST", "/api/v1/auth/2fa/confirm"),
    ("POST", "/api/v1/auth/2fa/verify"),
}


def make_client(migrated_database: MigratedDatabase, **overrides: object) -> TestClient:
    settings = Settings(
        app_env=AppEnv.TEST,
        database_url=migrated_database.app_url,
        session_cookie_secure=False,
        login_rate_limit_per_ip=1000,
        login_rate_limit_per_email=1000,
        **overrides,  # type: ignore[arg-type]
    )
    return TestClient(create_app(settings))


@pytest.fixture
def client(migrated_database: MigratedDatabase) -> Iterator[TestClient]:
    with make_client(migrated_database) as test_client:
        yield test_client


def password_login(client: TestClient, email: str) -> dict[str, str]:
    """Sign in with the password only; returns the headers a change needs."""
    response = client.post(
        "/api/v1/auth/login", json={"email": email, "password": MEMBER_PASSWORD}, headers=ORIGIN
    )
    assert response.status_code == 200, response.text
    return {**ORIGIN, "X-CSRF-Token": response.json()["csrf_token"]}


def enrol(client: TestClient, headers: dict[str, str]) -> tuple[str, list[str]]:
    """Set the second factor up; returns (secret, recovery codes)."""
    started = client.post("/api/v1/auth/2fa/enrol", headers=headers)
    assert started.status_code == 200, started.text
    secret = started.json()["secret"]
    code = totp.code_for_step(secret, totp.step_at(time.time()))
    confirmed = client.post("/api/v1/auth/2fa/confirm", json={"code": code}, headers=headers)
    assert confirmed.status_code == 200, confirmed.text
    return secret, confirmed.json()["recovery_codes"]


def audit_actions(owner_db: Database, user_id: UUID) -> list[str]:
    with owner_db.transaction(PLATFORM) as session:
        return list(
            session.scalars(
                text("SELECT action FROM audit_events WHERE entity_id = :u ORDER BY created_at"),
                {"u": user_id},
            )
        )


def user_id_of(client: TestClient) -> UUID:
    return UUID(client.get("/api/v1/me").json()["id"])


# --- T66: the gate ----------------------------------------------------------------------------


def test_a_password_alone_leaves_a_platform_admin_pending(
    client: TestClient, owner_db: Database
) -> None:
    password_login(client, platform_admin(owner_db))
    me = client.get("/api/v1/me")
    assert me.status_code == 200
    assert me.json()["second_factor"] == "PENDING"


def test_coaching_members_are_never_asked_for_a_second_factor(
    client: TestClient, owner_db: Database
) -> None:
    member = make_member(owner_db, "OWNER")
    headers = password_login(client, member.email)
    assert client.get("/api/v1/me").json()["second_factor"] == "NOT_REQUIRED"
    assert client.get("/api/v1/auth/2fa").status_code == 404
    assert client.post("/api/v1/auth/2fa/enrol", headers=headers).status_code == 404


def _signed_in_operations(client: TestClient) -> list[tuple[str, str]]:
    spec = client.app.openapi()  # type: ignore[attr-defined]
    found = []
    for path, methods in spec["paths"].items():
        for method, operation in methods.items():
            if any("sessionCookie" in need for need in operation.get("security", [])):
                found.append((method.upper(), path))
    return sorted(found)


def test_every_signed_in_endpoint_but_the_few_refuses_a_pending_admin(
    client: TestClient, owner_db: Database
) -> None:
    headers = password_login(client, platform_admin(owner_db))
    operations = _signed_in_operations(client)
    assert len(operations) > 100  # the walk really covers the API, not an empty list
    assert set(operations) >= ALLOWED_WHILE_PENDING
    for method, path in operations:
        if (method, path) in ALLOWED_WHILE_PENDING:
            continue
        url = re.sub(r"\{[^}]+\}", str(UUID(int=1)), path)
        response = client.request(method, url, headers=headers)
        assert response.status_code == 403, (method, path, response.status_code, response.text)
        assert response.json()["error"]["code"] == "SECOND_FACTOR_REQUIRED", (method, path)


def test_after_the_factor_is_passed_the_same_endpoints_open(
    client: TestClient, owner_db: Database
) -> None:
    headers = password_login(client, platform_admin(owner_db))
    assert client.get("/api/v1/audit-events", headers=headers).status_code == 403  # pending
    enrol(client, headers)
    assert client.get("/api/v1/me").json()["second_factor"] == "VERIFIED"
    assert client.get("/api/v1/audit-events", headers=headers).status_code == 200


def test_every_new_session_is_made_in_one_place() -> None:
    """The gate starts a session unverified in ``start_session``. A second place that creates
    sessions could skip it, so the only ``UserSession(`` in the code is that one."""
    makers = [
        path.relative_to(SRC).as_posix()
        for path in SRC.rglob("*.py")
        if re.search(r"(?<!class )\bUserSession\(", path.read_text(encoding="utf-8"))
    ]
    assert makers == ["modules/identity/service.py"], makers


def test_logging_out_works_while_pending(client: TestClient, owner_db: Database) -> None:
    headers = password_login(client, platform_admin(owner_db))
    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 204
    assert client.get("/api/v1/me").status_code == 401


# --- T67: enrolling and signing in ------------------------------------------------------------


def test_enrolling_gives_a_qr_picture_and_ten_recovery_codes_once(
    client: TestClient, owner_db: Database
) -> None:
    headers = password_login(client, platform_admin(owner_db))
    assert client.get("/api/v1/auth/2fa").json()["enrolled"] is False
    started = client.post("/api/v1/auth/2fa/enrol", headers=headers).json()
    assert started["otpauth_uri"].startswith("otpauth://totp/Qbank:")
    assert started["secret"] in started["otpauth_uri"]
    assert base64.b64decode(started["qr_png_base64"]).startswith(b"\x89PNG")
    # Not on yet: the factor counts only after the first right code.
    assert client.get("/api/v1/auth/2fa").json()["enrolled"] is False
    code = totp.code_for_step(started["secret"], totp.step_at(time.time()))
    confirmed = client.post("/api/v1/auth/2fa/confirm", json={"code": code}, headers=headers)
    assert len(set(confirmed.json()["recovery_codes"])) == 10
    status = client.get("/api/v1/auth/2fa").json()
    assert (status["enrolled"], status["session_verified"], status["recovery_remaining"]) == (
        True,
        True,
        10,
    )
    # A second attempt to set it up is refused, so the secret cannot be swapped.
    again = client.post("/api/v1/auth/2fa/enrol", headers=headers)
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "SECOND_FACTOR_ALREADY_ENROLLED"


def test_a_wrong_first_code_is_refused_and_recorded(client: TestClient, owner_db: Database) -> None:
    headers = password_login(client, platform_admin(owner_db))
    client.post("/api/v1/auth/2fa/enrol", headers=headers)
    wrong = client.post("/api/v1/auth/2fa/confirm", json={"code": "000000"}, headers=headers)
    assert wrong.status_code == 422
    assert wrong.json()["error"]["code"] == "SECOND_FACTOR_CODE_INVALID"
    assert client.get("/api/v1/me").json()["second_factor"] == "PENDING"
    assert "PLATFORM_2FA_FAILED" in audit_actions(owner_db, user_id_of(client))


def test_confirming_without_starting_is_a_clear_conflict(
    client: TestClient, owner_db: Database
) -> None:
    headers = password_login(client, platform_admin(owner_db))
    response = client.post("/api/v1/auth/2fa/confirm", json={"code": "123456"}, headers=headers)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "SECOND_FACTOR_NOT_STARTED"


def test_signing_in_again_needs_a_code(client: TestClient, owner_db: Database) -> None:
    email = platform_admin(owner_db)
    headers = password_login(client, email)
    # Set up here, not with `enrol`, to keep the exact code used: reading the clock again later
    # gives a new, unused code whenever a 30-second boundary passed in between.
    secret = client.post("/api/v1/auth/2fa/enrol", headers=headers).json()["secret"]
    used_step = totp.step_at(time.time())
    used = totp.code_for_step(secret, used_step)
    confirmed = client.post("/api/v1/auth/2fa/confirm", json={"code": used}, headers=headers)
    assert confirmed.status_code == 200, confirmed.text
    client.cookies.clear()

    headers = password_login(client, email)
    assert client.get("/api/v1/me").json()["second_factor"] == "PENDING"
    assert client.get("/api/v1/auth/2fa").json()["enrolled"] is True
    # The code that set it up cannot be used again...
    assert (
        client.post("/api/v1/auth/2fa/verify", json={"code": used}, headers=headers).status_code
        == 422
    )
    # ...the next one can.
    nxt = totp.code_for_step(secret, used_step + 1)
    done = client.post("/api/v1/auth/2fa/verify", json={"code": nxt}, headers=headers)
    assert done.status_code == 200, done.text
    assert client.get("/api/v1/me").json()["second_factor"] == "VERIFIED"
    # Replay: a second session cannot use the same code.
    client.cookies.clear()
    headers = password_login(client, email)
    again = client.post("/api/v1/auth/2fa/verify", json={"code": nxt}, headers=headers)
    assert again.status_code == 422


def test_five_wrong_codes_lock_the_check_and_a_recovery_code_still_works(
    client: TestClient, owner_db: Database
) -> None:
    email = platform_admin(owner_db)
    headers = password_login(client, email)
    secret, codes = enrol(client, headers)
    client.cookies.clear()
    headers = password_login(client, email)
    for _ in range(second_factor.MAX_FAILURES):
        wrong = client.post("/api/v1/auth/2fa/verify", json={"code": "000000"}, headers=headers)
        assert wrong.status_code == 422
    locked = client.post("/api/v1/auth/2fa/verify", json={"code": "000000"}, headers=headers)
    assert locked.status_code == 429
    assert int(locked.headers["Retry-After"]) > 0
    # Even the right code is refused while locked.
    right = totp.code_for_step(secret, totp.step_at(time.time()) + 1)
    assert (
        client.post("/api/v1/auth/2fa/verify", json={"code": right}, headers=headers).status_code
        == 429
    )
    assert client.get("/api/v1/auth/2fa").json()["locked_until"] is not None
    # A recovery code gets the owner in anyway, and clears the lock.
    used = client.post(
        "/api/v1/auth/2fa/verify", json={"recovery_code": codes[0].upper()}, headers=headers
    )
    assert used.status_code == 200
    assert used.json()["recovery_remaining"] == 9
    assert client.get("/api/v1/me").json()["second_factor"] == "VERIFIED"
    actions = audit_actions(owner_db, user_id_of(client))
    assert "PLATFORM_2FA_RECOVERY_USED" in actions and "PLATFORM_2FA_FAILED" in actions


def test_a_recovery_code_works_only_once_and_a_made_up_one_never(
    client: TestClient, owner_db: Database
) -> None:
    email = platform_admin(owner_db)
    headers = password_login(client, email)
    _, codes = enrol(client, headers)
    client.cookies.clear()
    headers = password_login(client, email)
    invented = second_factor.new_recovery_codes()[0]
    bad = client.post("/api/v1/auth/2fa/verify", json={"recovery_code": invented}, headers=headers)
    assert bad.status_code == 422
    good = client.post("/api/v1/auth/2fa/verify", json={"recovery_code": codes[1]}, headers=headers)
    assert good.status_code == 200
    client.cookies.clear()
    headers = password_login(client, email)
    reuse = client.post(
        "/api/v1/auth/2fa/verify", json={"recovery_code": codes[1]}, headers=headers
    )
    assert reuse.status_code == 422


def test_verify_needs_exactly_one_kind_of_code(client: TestClient, owner_db: Database) -> None:
    headers = password_login(client, platform_admin(owner_db))
    both = client.post(
        "/api/v1/auth/2fa/verify", json={"code": "123456", "recovery_code": "x"}, headers=headers
    )
    neither = client.post("/api/v1/auth/2fa/verify", json={}, headers=headers)
    assert both.status_code == neither.status_code == 400


def test_verifying_before_setting_up_is_a_clear_conflict(
    client: TestClient, owner_db: Database
) -> None:
    headers = password_login(client, platform_admin(owner_db))
    response = client.post("/api/v1/auth/2fa/verify", json={"code": "123456"}, headers=headers)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "SECOND_FACTOR_NOT_ENROLLED"


def test_a_verified_session_cannot_verify_again(client: TestClient, owner_db: Database) -> None:
    headers = password_login(client, platform_admin(owner_db))
    enrol(client, headers)
    again = client.post("/api/v1/auth/2fa/verify", json={"code": "123456"}, headers=headers)
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "SECOND_FACTOR_ALREADY_VERIFIED"


def test_new_recovery_codes_need_a_verified_session_and_replace_the_old(
    client: TestClient, owner_db: Database
) -> None:
    email = platform_admin(owner_db)
    headers = password_login(client, email)
    _, old = enrol(client, headers)
    client.cookies.clear()
    pending = password_login(client, email)
    refused = client.post("/api/v1/auth/2fa/recovery-codes", headers=pending)
    assert refused.status_code == 403
    assert refused.json()["error"]["code"] == "SECOND_FACTOR_REQUIRED"
    client.post("/api/v1/auth/2fa/verify", json={"recovery_code": old[0]}, headers=pending)

    fresh = client.post("/api/v1/auth/2fa/recovery-codes", headers=pending).json()["recovery_codes"]
    assert len(fresh) == 10 and not set(fresh) & set(old)
    assert client.get("/api/v1/auth/2fa").json()["recovery_remaining"] == 10
    client.cookies.clear()
    headers = password_login(client, email)
    stale = client.post("/api/v1/auth/2fa/verify", json={"recovery_code": old[2]}, headers=headers)
    assert stale.status_code == 422
    ok = client.post("/api/v1/auth/2fa/verify", json={"recovery_code": fresh[0]}, headers=headers)
    assert ok.status_code == 200
    assert "PLATFORM_2FA_CODES_REGENERATED" in audit_actions(owner_db, user_id_of(client))


def test_the_audit_log_never_holds_a_code(client: TestClient, owner_db: Database) -> None:
    email = platform_admin(owner_db)
    headers = password_login(client, email)
    secret, codes = enrol(client, headers)
    client.post("/api/v1/auth/2fa/recovery-codes", headers=headers)
    with owner_db.transaction(PLATFORM) as session:
        rows = session.execute(
            text("SELECT action, after::text AS after FROM audit_events WHERE action LIKE '%2FA%'")
        ).all()
    blob = " ".join(f"{row.action} {row.after}" for row in rows)
    assert "PLATFORM_2FA_ENROLLED" in blob
    assert secret not in blob and not any(code in blob for code in codes)


def test_without_a_master_key_setting_up_says_so_clearly(
    migrated_database: MigratedDatabase, owner_db: Database
) -> None:
    email = platform_admin(owner_db)
    with make_client(migrated_database, ai_keys_master_key="") as no_key:
        headers = password_login(no_key, email)
        response = no_key.post("/api/v1/auth/2fa/enrol", headers=headers)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SECOND_FACTOR_UNAVAILABLE"
    assert "AI_KEYS_MASTER_KEY" in response.json()["error"]["message"]


# --- T67: the operator's way back -------------------------------------------------------------


def test_the_operator_reset_removes_the_factor_and_ends_the_sessions(
    client: TestClient, owner_db: Database
) -> None:
    email = platform_admin(owner_db)
    headers = password_login(client, email)
    _, codes = enrol(client, headers)
    user_id = user_id_of(client)

    assert second_factor.reset(owner_db, email.upper()) is True
    assert client.get("/api/v1/me").status_code == 401  # the old session is over

    again = password_login(client, email)
    assert client.get("/api/v1/me").json()["second_factor"] == "PENDING"
    assert client.get("/api/v1/auth/2fa").json()["enrolled"] is False
    refused = client.post(
        "/api/v1/auth/2fa/verify", json={"recovery_code": codes[0]}, headers=again
    )
    assert refused.status_code == 409  # not set up: the old codes are gone with the factor
    enrol(client, again)  # and it can be set up afresh
    assert "PLATFORM_2FA_RESET" in audit_actions(owner_db, user_id)


def test_the_operator_reset_knows_only_platform_admins(
    owner_db: Database,
) -> None:
    member = make_member(owner_db, "OWNER")
    assert second_factor.reset(owner_db, member.email) is False
    assert second_factor.reset(owner_db, "nobody@example.com") is False


def test_the_reset_command(
    monkeypatch: pytest.MonkeyPatch,
    migrated_database: MigratedDatabase,
    owner_db: Database,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("MIGRATION_DATABASE_URL", migrated_database.owner_url)
    email = f"reset-{secrets.token_hex(4)}@example.com"
    create_platform_admin(owner_db, email, "Admin", MEMBER_PASSWORD)
    assert cli.main(["reset-platform-2fa", "--email", email]) == 0
    assert "must set it up again" in capsys.readouterr().out
    assert cli.main(["reset-platform-2fa", "--email", "nobody@example.com"]) == 1


def test_key_rotation_reseals_second_factor_secrets(client: TestClient, owner_db: Database) -> None:
    email = platform_admin(owner_db)
    headers = password_login(client, email)
    secret, _ = enrol(client, headers)
    user_id = user_id_of(client)
    old = client.app.state.ai_keyring  # type: ignore[attr-defined]
    assert isinstance(old, Keyring)
    # Rotate: a new master key k2 seals from now on; the old one stays only to open what it sealed.
    fresh = secrets.token_bytes(32)
    rotated = Keyring("k2", {"k2": fresh, old.current_id: old._keys[old.current_id]})
    with owner_db.transaction(PLATFORM) as session:
        resealed, _ = second_factor.reseal_all(session, rotated, user_id=user_id)
        row = session.execute(
            text("SELECT ciphertext, nonce, key_id FROM user_second_factors WHERE user_id = :u"),
            {"u": user_id},
        ).one()
    assert resealed == 1 and row.key_id == "k2"
    # With only the new key the secret still opens, and is the one that was set up.
    opened = Keyring("k2", {"k2": fresh}).open(
        Sealed(bytes(row.ciphertext), bytes(row.nonce), row.key_id),
        context=f"second-factor|{user_id}",
    )
    assert opened == secret


def test_key_rotation_changes_nothing_when_a_secret_cannot_be_opened(
    client: TestClient, owner_db: Database
) -> None:
    email = platform_admin(owner_db)
    enrol(client, password_login(client, email))
    user_id = user_id_of(client)
    unrelated = Keyring("k9", {"k9": secrets.token_bytes(32)})  # does not know the old key
    with pytest.raises(KeyUnreadable), owner_db.transaction(PLATFORM) as session:
        second_factor.reseal_all(session, unrelated, user_id=user_id)


def test_a_secret_that_cannot_be_opened_is_reported_not_crashed(
    client: TestClient, owner_db: Database, migrated_database: MigratedDatabase
) -> None:
    email = platform_admin(owner_db)
    headers = password_login(client, email)
    enrol(client, headers)
    client.cookies.clear()
    # The server now has a different master key from the one that sealed the secret.
    other_key = base64.b64encode(secrets.token_bytes(32)).decode()
    with make_client(migrated_database, ai_keys_master_key=other_key) as changed:
        pending = password_login(changed, email)
        response = changed.post("/api/v1/auth/2fa/verify", json={"code": "123456"}, headers=pending)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SECOND_FACTOR_UNAVAILABLE"
    assert "reset your second factor" in response.json()["error"]["message"]
